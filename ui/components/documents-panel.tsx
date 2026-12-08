"use client";

import { FormEvent, useCallback, useEffect, useState } from "react";
import {
  ApiError,
  embedDocument,
  listDocumentsWithStats,
  uploadDocument,
  type DocumentUpload,
  type DocumentWithStats,
} from "@/lib/api";
import { documentState, formatTimestamp } from "@/lib/format";

export function DocumentsPanel({ businessId }: { businessId: string }) {
  const [documents, setDocuments] = useState<DocumentWithStats[]>([]);
  const [loadedFor, setLoadedFor] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [file, setFile] = useState<File | null>(null);
  const [fileKey, setFileKey] = useState(0);
  const [uploading, setUploading] = useState(false);
  const [uploadResult, setUploadResult] = useState<DocumentUpload | null>(null);
  const [retryingId, setRetryingId] = useState<string | null>(null);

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

  async function onUpload(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!file) return;
    setUploading(true);
    setError(null);
    setUploadResult(null);
    try {
      const result = await uploadDocument(businessId, file);
      setUploadResult(result);
      setFile(null);
      setFileKey((current) => current + 1);
      setLoading(true);
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not upload the document");
    } finally {
      setUploading(false);
    }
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

  return (
    <div className="space-y-6">
      <div className="rounded-xl border border-line bg-surface px-4 py-3 text-sm leading-6 text-muted">
        Upload a document, then wait until its state is Embedded. Chat answers only use embedded
        chunks. If embedding stops early, use Retry embedding.
      </div>
      <form onSubmit={onUpload} className="flex flex-wrap items-end gap-3">
        <label className="text-sm">
          Upload a PDF, TXT, or Markdown file
          <input
            key={fileKey}
            type="file"
            accept=".pdf,.txt,.md,text/plain,application/pdf"
            className="mt-1 block text-sm"
            onChange={(event) => setFile(event.target.files?.[0] ?? null)}
          />
        </label>
        <button
          type="submit"
          disabled={!file || uploading}
          className="h-10 rounded-full bg-accent px-3.5 text-sm font-medium text-white disabled:opacity-50"
        >
          {uploading ? "Uploading…" : "Upload"}
        </button>
      </form>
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
      {loadedFor === businessId && !loading && !error && documents.length === 0 ? (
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
                    <td className="px-3 py-2 break-all">{document.filename}</td>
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
