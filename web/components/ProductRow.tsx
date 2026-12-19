import type { Product } from "@/lib/api";
import ProductCard from "./ProductCard";

export type RowState =
  | { status: "loading" }
  | { status: "error"; message: string }
  | { status: "ready"; products: Product[] };

// 2 columns on a phone, 3 on a tablet, 4 to 5 on a desktop.
const GRID = "grid grid-cols-2 gap-4 md:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5";

export default function ProductRow({ title, state }: { title: string; state: RowState }) {
  return (
    <section className="mt-8">
      <h2 className="mb-4 text-xl font-semibold text-ink">{title}</h2>

      {state.status === "loading" && (
        <div role="status" aria-label="Loading products" className={GRID}>
          {Array.from({ length: 10 }, (_, i) => (
            <div key={i} className="aspect-[3/4] animate-pulse rounded-lg bg-line" />
          ))}
        </div>
      )}

      {state.status === "error" && (
        <p role="alert" className="rounded-lg border border-line bg-card p-4 text-error">
          {state.message}
        </p>
      )}

      {state.status === "ready" && state.products.length === 0 && (
        <p className="rounded-lg border border-line bg-card p-4 text-muted">
          No products to show yet.
        </p>
      )}

      {state.status === "ready" && state.products.length > 0 && (
        <div className={GRID}>
          {state.products.map((p) => (
            <ProductCard key={p.article_id} product={p} />
          ))}
        </div>
      )}
    </section>
  );
}
