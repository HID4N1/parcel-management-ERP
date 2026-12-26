"use client";
import { useEffect, useState } from "react";
import { parcelsService, type Quote } from "@/services/parcels.service";
import type { PreviewInput } from "@/services/pricing.service";
import { pricingInputKey } from "@/lib/parcel-pricing";

export function useParcelQuote(input: PreviewInput, enabled = true) {
  const key = pricingInputKey(input);
  const [state, setState] = useState<{ key: string; status: "pending" | "ready" | "error"; quote?: Quote; error?: unknown } | null>(null);
  const [retry, setRetry] = useState(0);
  useEffect(() => {
    if (!enabled || !key) return;
    const controller = new AbortController();
    let active = true;
    const timer = setTimeout(() => {
      setState({ key, status: "pending" });
      parcelsService.quote(JSON.parse(key) as PreviewInput, controller.signal).then(quote => {
        if (active) setState({ key, status: "ready", quote });
      }).catch(error => { if (active) setState({ key, status: "error", error }); });
    }, 300);
    return () => { active = false; clearTimeout(timer); controller.abort(); };
  }, [key, enabled, retry]);
  const current = enabled && key && state?.key === key ? state : null;
  return { quote: current?.status === "ready" ? current.quote! : null,
    pending: !!(enabled && key && (!current || current.status === "pending")),
    invalid: !key, error: current?.error,
    retry: () => { setState(null); setRetry(value => value + 1); },
    accept: (quote: Quote) => { if (key) setState({ key, status: "ready", quote }); } };
}
