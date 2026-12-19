import Link from "next/link";

// Search and the user switcher do nothing yet. They come in later tasks.
export default function Header() {
  return (
    <header className="border-b border-line bg-card">
      <div className="mx-auto flex max-w-7xl items-center gap-4 px-4 py-3">
        <Link href="/" className="text-xl font-semibold text-accent">
          ShopLens
        </Link>
        <input
          type="search"
          name="q"
          aria-label="Search products"
          placeholder="Search products"
          className="min-w-0 flex-1 rounded-lg border border-line bg-canvas px-3 py-2 text-base text-ink"
        />
        <Link href="/cart" className="text-sm font-medium text-ink">
          Cart
        </Link>
      </div>
    </header>
  );
}
