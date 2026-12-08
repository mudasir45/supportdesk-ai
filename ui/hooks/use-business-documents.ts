"use client";

import { useEffect, useState } from "react";
import { listDocuments } from "@/lib/api";

export type DocumentHints =
  | { status: "loading" }
  | { status: "ready"; filenames: string[] }
  | { status: "error" };

export function useBusinessDocuments(businessId: string): DocumentHints {
  const [state, setState] = useState<{ id: string; hints: DocumentHints } | null>(null);

  useEffect(() => {
    let cancelled = false;
    listDocuments(businessId)
      .then((documents) => {
        if (cancelled) return;
        setState({
          id: businessId,
          hints: {
            status: "ready",
            filenames: documents.map((document) => document.filename),
          },
        });
      })
      .catch(() => {
        if (!cancelled) setState({ id: businessId, hints: { status: "error" } });
      });
    return () => {
      cancelled = true;
    };
  }, [businessId]);

  if (!state || state.id !== businessId) return { status: "loading" };
  return state.hints;
}
