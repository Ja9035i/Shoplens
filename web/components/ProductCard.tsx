import type { Product } from "@/lib/api";

export default function ProductCard({ product }: { product: Product }) {
  return (
    <article className="rounded-lg border border-line bg-card p-3">
      {/* Grey placeholder in a 3:4 box. Real images come later. */}
      <div
        data-testid="product-image"
        className="aspect-[3/4] w-full rounded-lg bg-line"
        aria-hidden="true"
      />
      <h3 className="mt-3 truncate text-base font-medium text-ink">{product.name}</h3>
      <p className="truncate text-sm text-muted">
        {product.colour} · {product.product_type}
      </p>
    </article>
  );
}
