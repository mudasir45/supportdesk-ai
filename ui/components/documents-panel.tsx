"use client";

import { DragEvent, useCallback, useEffect, useId, useRef, useState } from "react";
import { Check, FileText, FileUp, LoaderCircle, X } from "lucide-react";
import {
  ApiError,
  embedDocument,
  listDocumentsWithStats,
  streamDocumentUpload,
  type DocumentUpload,
  type DocumentUploadProgress,
  type DocumentWithStats,
} from "@/lib/api";
import { documentState, formatBytes, formatTimestamp } from "@/lib/format";

const ACCEPT = ".pdf,.txt,.md,text/plain,text/markdown,application/pdf";
const ALLOWED_EXTENSIONS = [".pdf", ".txt", ".md"] as const;

const STEPS = [
  { id: "reading", label: "Reading the file" },
  { id: "chunking", label: "Splitting into chunks" },
  { id: "saving", label: "Saving chunks" },
  { id: "embedding", label: "Embedding chunks" },
  { id: "profiling", label: "Writing a short summary" },
] as const;

type QueuedFile = {
  id: string;
  file: File;
  preview: string | null;
  kind: "pdf" | "text";
};

function extensionOf(name: string): string {
  const dot = name.lastIndexOf(".");
  return dot >= 0 ? name.slice(dot).toLowerCase() : "";
}

function isAllowedFile(file: File): boolean {
  return (ALLOWED_EXTENSIONS as readonly string[]).includes(extensionOf(file.name));
}

function stepIndex(phase: string | null): number {
  if (!phase) return -1;
  return STEPS.findIndex((step) => step.id === phase);
}

async function toQueued(file: File): Promise<QueuedFile> {
  const ext = extensionOf(file.name);
  if (ext === ".pdf") {
    return {
      id: `${file.name}-${file.size}-${file.lastModified}-${crypto.randomUUID()}`,
      file,
      preview: URL.createObjectURL(file),
      kind: "pdf",
    };
  }
  const text = await file.text();
  return {
    id: `${file.name}-${file.size}-${file.lastModified}-${crypto.randomUUID()}`,
    file,
    preview: text.slice(0, 800),
    kind: "text",
  };
}

export function DocumentsPanel({ businessId }: { businessId: string }) {
  const inputId = useId();
  const inputRef = useRef<HTMLInputElement>(null);
  const [documents, setDocuments] = useState<DocumentWithStats[]>([]);
  const [loadedFor, setLoadedFor] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [queue, setQueue] = useState<QueuedFile[]>([]);
  const [uploading, setUploading] = useState(false);
  const [activeId, setActiveId] = useState<string | null>(null);
  const [progress, setProgress] = useState<DocumentUploadProgress | null>(null);
  const [uploadResult, setUploadResult] = useState<DocumentUpload | null>(null);
  const [retryingId, setRetryingId] = useState<string | null>(null);
  const [dragging, setDragging] = useState(false);
  const [fileKey, setFileKey] = useState(0);
  const inFlight = useRef(false);
  const queueRef = useRef<QueuedFile[]>([]);
  queueRef.current = queue;

  const load = useCallback(async () => {
    try {
      const rows = await listDocumentsWithStats(businessId);
      setDocuments(rows);
      setLoadedFor(businessId);
      setError(null);
    } catch (err) {
      setLoadedFor(businessId);
      setError(err instanceof ApiError ? err.message : "Could not load documents");
    } finally {
      setLoading(false);
    }
  }, [businessId]);

  useEffect(() => {
    let cancelled = false;
    listDocumentsWithStats(businessId)
      .then((rows) => {
        if (cancelled) return;
        setDocuments(rows);
        setLoadedFor(businessId);
        setError(null);
      })
      .catch((err: unknown) => {
        if (cancelled) return;
        setLoadedFor(businessId);
        setError(err instanceof ApiError ? err.message : "Could not load documents");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [businessId]);

  useEffect(() => {
    return () => {
      for (const item of queueRef.current) {
        if (item.kind === "pdf" && item.preview) URL.revokeObjectURL(item.preview);
      }
    };
  }, []);

  async function addFiles(files: File[]) {
    if (uploading) return;
    const picked = files.filter((file) => file.size > 0);
    const accepted = picked.filter(isAllowedFile);
    const rejected = picked.filter((file) => !isAllowedFile(file));
    if (accepted.length === 0) {
      setError("Only PDF, TXT, and Markdown files can be uploaded.");
      return;
    }
    setError(
      rejected.length
        ? `Skipped ${rejected.map((file) => file.name).join(", ")}. Only PDF, TXT, and Markdown are allowed.`
        : null,
    );
    const queued = await Promise.all(accepted.map(toQueued));
    setQueue((current) => [...current, ...queued]);
    setFileKey((current) => current + 1);
    if (inputRef.current) inputRef.current.value = "";
  }

  function removeQueued(id: string) {
    setQueue((current) => {
      const next = current.filter((item) => item.id !== id);
      const removed = current.find((item) => item.id === id);
      if (removed?.kind === "pdf" && removed.preview) URL.revokeObjectURL(removed.preview);
      return next;
    });
  }

  async function uploadQueued() {
    if (inFlight.current || queue.length === 0) return;
    inFlight.current = true;
    setUploading(true);
    setUploadResult(null);
    setError(null);
    const pending = [...queue];
    try {
      let last: DocumentUpload | null = null;
      for (const item of pending) {
        setActiveId(item.id);
        setProgress({ phase: "reading", detail: `Reading ${item.file.name}.` });
        last = await streamDocumentUpload(businessId, item.file, setProgress);
        if (item.kind === "pdf" && item.preview) URL.revokeObjectURL(item.preview);
        setQueue((current) => current.filter((row) => row.id !== item.id));
      }
      setUploadResult(last);
      setLoading(true);
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not upload the document");
    } finally {
      setUploading(false);
      setActiveId(null);
      setProgress(null);
      inFlight.current = false;
    }
  }

  function onDragEnter(event: DragEvent<HTMLDivElement>) {
    event.preventDefault();
    event.stopPropagation();
    if (uploading) return;
    const from = event.relatedTarget as Node | null;
    if (from && event.currentTarget.contains(from)) return;
    setDragging(true);
  }

  function onDragOver(event: DragEvent<HTMLDivElement>) {
    event.preventDefault();
    event.stopPropagation();
    event.dataTransfer.dropEffect = uploading ? "none" : "copy";
  }

  function onDragLeave(event: DragEvent<HTMLDivElement>) {
    event.preventDefault();
    event.stopPropagation();
    const to = event.relatedTarget as Node | null;
    if (to && event.currentTarget.contains(to)) return;
    setDragging(false);
  }

  function onDrop(event: DragEvent<HTMLDivElement>) {
    event.preventDefault();
    event.stopPropagation();
    setDragging(false);
    if (uploading) return;
    void addFiles(Array.from(event.dataTransfer.files));
  }

  async function retry(documentId: string) {
    setRetryingId(documentId);
    setError(null);
    try {
      await embedDocument(businessId, documentId);
      setLoading(true);
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not embed the document");
    } finally {
      setRetryingId(null);
    }
  }

  const currentStep = stepIndex(progress?.phase ?? null);
  const active = queue.find((item) => item.id === activeId) ?? queue[0] ?? null;

  return (
    <div className="space-y-6">
      <div className="rounded-xl border border-line bg-surface px-4 py-3 text-sm leading-6 text-muted">
        Choose or drop a file to preview it, then click Upload. Chat answers only use embedded
        chunks. If embedding stops early, use Retry embedding.
      </div>
      <div
        onDragEnter={onDragEnter}
        onDragOver={onDragOver}
        onDragLeave={onDragLeave}
        onDrop={onDrop}
        className={[
          "rounded-xl border border-dashed bg-surface transition-[border-color,background-color] duration-150",
          dragging
            ? "border-accent bg-[color-mix(in_srgb,var(--accent)_8%,white)]"
            : "border-line",
        ].join(" ")}
      >
        <input
          key={fileKey}
          ref={inputRef}
          id={inputId}
          type="file"
          accept={ACCEPT}
          multiple
          disabled={uploading}
          className="sr-only"
          onChange={(event) => {
            void addFiles(Array.from(event.target.files ?? []));
          }}
        />
        {queue.length === 0 ? (
          <label htmlFor={inputId} className="block cursor-pointer px-5 py-8 text-center">
            <FileUp className="mx-auto size-7 text-accent" strokeWidth={1.75} aria-hidden />
            <p className="mt-3 text-sm font-medium text-ink">
              {dragging ? "Drop to add files" : "Drop files here, or click to choose"}
            </p>
            <p className="mt-1 text-sm text-muted">PDF, TXT, or Markdown. Preview first, then upload.</p>
          </label>
        ) : (
          <div className="space-y-4 p-4">
            {queue.map((item) => (
              <article
                key={item.id}
                className={[
                  "rounded-lg border border-line bg-paper p-3",
                  item.id === activeId ? "border-accent" : "",
                ].join(" ")}
              >
                <div className="flex items-start gap-3">
                  <FileText className="mt-0.5 size-5 shrink-0 text-accent" aria-hidden />
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-sm font-medium text-ink">{item.file.name}</p>
                    <p className="text-sm text-muted">
                      {extensionOf(item.file.name).slice(1).toUpperCase()} · {formatBytes(item.file.size)}
                    </p>
                  </div>
                  {uploading ? null : (
                    <button
                      type="button"
                      className="rounded-full p-1 text-muted hover:bg-surface hover:text-ink"
                      onClick={() => removeQueued(item.id)}
                      aria-label={`Remove ${item.file.name}`}
                    >
                      <X className="size-4" />
                    </button>
                  )}
                </div>
                {item.kind === "pdf" && item.preview ? (
                  <iframe
                    title={`Preview of ${item.file.name}`}
                    src={item.preview}
                    className="mt-3 h-56 w-full rounded-md border border-line bg-white"
                  />
                ) : item.preview ? (
                  <pre className="mt-3 max-h-40 overflow-auto rounded-md border border-line bg-white px-3 py-2 text-xs leading-5 text-ink whitespace-pre-wrap">
                    {item.preview}
                    {item.file.size > 800 ? "…" : ""}
                  </pre>
                ) : null}
              </article>
            ))}
            <div className="flex flex-wrap items-center gap-2">
              <button
                type="button"
                onClick={() => void uploadQueued()}
                disabled={uploading || queue.length === 0}
                className="h-10 rounded-full bg-accent px-4 text-sm font-medium text-white disabled:opacity-50"
              >
                {uploading ? "Uploading…" : queue.length === 1 ? "Upload file" : `Upload ${queue.length} files`}
              </button>
              <label
                htmlFor={inputId}
                className={`h-10 cursor-pointer rounded-full border border-line px-4 text-sm leading-10 text-ink ${uploading ? "pointer-events-none opacity-50" : "hover:bg-paper"}`}
              >
                Add files
              </label>
            </div>
          </div>
        )}
      </div>
      {uploading && progress ? (
        <div
          className="rounded-xl border border-line bg-surface px-4 py-4"
          role="status"
          aria-live="polite"
          aria-busy="true"
        >
          <div className="flex items-center gap-2">
            <LoaderCircle className="ingest-spinner size-4 text-accent" aria-hidden />
            <p className="text-sm font-medium text-ink">
              {active ? `Working on ${active.file.name}` : "Working on your file"}
            </p>
          </div>
          <ol className="mt-3 space-y-2">
            {STEPS.map((step, index) => {
              const done = currentStep > index;
              const current = currentStep === index;
              return (
                <li key={step.id} className="flex items-start gap-2 text-sm">
                  <span className="mt-0.5 grid size-4 place-items-center">
                    {done ? (
                      <Check className="size-4 text-ok" aria-hidden />
                    ) : current ? (
                      <LoaderCircle className="ingest-spinner size-3.5 text-accent" aria-hidden />
                    ) : (
                      <span className="size-1.5 rounded-full bg-line" aria-hidden />
                    )}
                  </span>
                  <span className={current ? "text-ink" : "text-muted"}>
                    {step.label}
                    {current && progress.detail ? (
                      <span className="mt-0.5 block text-muted">{progress.detail}</span>
                    ) : null}
                  </span>
                </li>
              );
            })}
          </ol>
        </div>
      ) : null}
      {uploadResult ? (
        <p className="text-sm text-ok">
          {uploadResult.filename} is {uploadResult.status}. {uploadResult.chunks_embedded} of{" "}
          {uploadResult.chunks_created} chunks embedded.
        </p>
      ) : null}
      {error ? (
        <p role="alert" className="text-sm text-danger">
          {error}
        </p>
      ) : null}
      {loadedFor !== businessId || loading ? (
        <p className="text-sm text-muted">Loading documents…</p>
      ) : null}
      {loadedFor === businessId && !loading && !error && documents.length === 0 && queue.length === 0 ? (
        <p className="text-sm text-muted">No documents yet.</p>
      ) : null}
      {loadedFor === businessId && !loading && documents.length > 0 ? (
        <div className="overflow-x-auto border border-line bg-surface">
          <table className="w-full min-w-[36rem] text-left text-sm">
            <thead className="border-b border-line text-muted">
              <tr>
                <th className="px-3 py-2 font-medium">File</th>
                <th className="px-3 py-2 font-medium">Added</th>
                <th className="px-3 py-2 font-medium">Chunks</th>
                <th className="px-3 py-2 font-medium">State</th>
                <th className="px-3 py-2 font-medium">Action</th>
              </tr>
            </thead>
            <tbody>
              {documents.map((document) => {
                const state = documentState(document.chunkCount, document.embeddedCount);
                return (
                  <tr key={document.id} className="border-b border-line last:border-b-0">
                    <td className="px-3 py-2 break-all">
                      {document.display_title || document.filename}
                    </td>
                    <td className="px-3 py-2 whitespace-nowrap">
                      {formatTimestamp(document.created_at)}
                    </td>
                    <td className="px-3 py-2 font-mono text-xs">
                      {document.embeddedCount}/{document.chunkCount}
                    </td>
                    <td className="px-3 py-2">{state}</td>
                    <td className="px-3 py-2">
                      {state === "Embedding incomplete" ? (
                        <button
                          type="button"
                          className="border border-line px-2 py-1 text-xs"
                          disabled={retryingId === document.id}
                          onClick={() => retry(document.id)}
                        >
                          {retryingId === document.id ? "Embedding…" : "Retry embedding"}
                        </button>
                      ) : (
                        <span className="text-muted">—</span>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      ) : null}
    </div>
  );
}
