"use client";

import { useEffect, useState } from "react";
import ProductRow, { type RowState } from "@/components/ProductRow";
import { fetchTrending } from "@/lib/api";

// A Client Component: it fetches in the browser, so the page can show
// loading, empty and error states while the data is on its way.
export default function Home() {
  const [state, setState] = useState<RowState>({ status: "loading" });

  useEffect(() => {
    let cancelled = false;
    fetchTrending()
      .then((products) => {
        if (!cancelled) setState({ status: "ready", products });
      })
      .catch((error: Error) => {
        if (!cancelled) setState({ status: "error", message: error.message });
      });
    // If the page closes before the answer comes, ignore the answer.
    return () => {
      cancelled = true;
    };
  }, []);

  return <ProductRow title="Trending now" state={state} />;
}
