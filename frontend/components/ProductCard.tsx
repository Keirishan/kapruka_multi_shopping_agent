import {
  Check,
  ImageOff,
  RefreshCw,
  ShoppingCart,
  Sparkles,
  X,
} from "lucide-react";

import type { Product } from "@/features/concierge/types";

const categoryIcons: Record<string, string> = {
  cakes: "🎂",
  flowers: "💐",
  chocolates: "🍫",
  personalized: "✍️",
  hampers: "🧺",
  groceries: "🛒",
  fruits: "🍎",
  oats: "🌾",
  wellness: "🌿",
};

export function ProductCard({
  product,
  selected,
  onToggle,
  onAlternatives,
}: {
  product: Product;
  selected: boolean;
  onToggle: (product: Product) => void;
  onAlternatives: (product: Product) => void;
}) {
  const badge =
    product.delivery_tags.some((tag) => tag.toLowerCase().includes("same"))
      ? "Same-day"
      : product.confidence >= 90
        ? "Top match"
        : "AI pick";

  return (
    <article
      className={`group flex min-w-[270px] flex-1 flex-col overflow-hidden rounded-[1.5rem] border bg-white shadow-card transition duration-300 hover:-translate-y-1 hover:shadow-soft ${
        selected ? "border-leaf ring-2 ring-leaf/10" : "border-black/[0.06]"
      }`}
    >
      <div className="relative h-44 overflow-hidden bg-gradient-to-br from-[#f5eed8] via-[#faf8ee] to-[#dfeede]">
        {product.image_url ? (
          <div
            role="img"
            aria-label={product.name}
            className="h-full w-full bg-contain bg-center bg-no-repeat transition duration-500 group-hover:scale-[1.04]"
            style={{ backgroundImage: `url("${product.image_url}")` }}
          />
        ) : (
          <div className="flex h-full items-center justify-center">
            <span className="text-6xl" aria-hidden>
              {categoryIcons[product.category.toLowerCase()] ?? "🎁"}
            </span>
            <span className="sr-only">
              <ImageOff size={18} /> Product image unavailable
            </span>
          </div>
        )}
        <span className="absolute left-3 top-3 inline-flex items-center gap-1 rounded-full bg-white/95 px-2.5 py-1 text-[10px] font-extrabold text-leaf shadow-sm backdrop-blur">
          <Sparkles size={11} /> {badge}
        </span>
        <span className="absolute right-3 top-3 rounded-full bg-white/95 px-2.5 py-1 text-[10px] font-bold text-ink/55 shadow-sm backdrop-blur">
          {product.confidence}% match
        </span>
      </div>

      <div className="flex flex-1 flex-col p-4">
        <div className="mb-2 flex items-center justify-between gap-2 text-[10px] font-bold uppercase tracking-[0.14em] text-leaf">
          <span>{product.category}</span>
          <span
            className={`inline-flex items-center gap-1 ${
              product.available ? "text-ink/45" : "text-red-600"
            }`}
          >
            {product.available ? <Check size={11} /> : <X size={11} />}
            {product.available ? "Available" : "Unavailable"}
          </span>
        </div>
        <h3 className="line-clamp-2 min-h-12 text-base font-black leading-snug">
          {product.name}
        </h3>
        <p className="mt-2 line-clamp-2 min-h-10 text-xs leading-5 text-ink/50">
          {product.reason || "Live Kapruka option matched to your request."}
        </p>

        <div className="mt-auto pt-4">
          <p className="text-[10px] font-medium text-ink/40">Kapruka price</p>
          <p className="text-xl font-black tracking-[-0.02em]">
            <span className="mr-1 text-xs font-bold text-ink/45">LKR</span>
            {product.price.toLocaleString()}
          </p>
          <div className="mt-3 flex gap-2">
            <button
              type="button"
              onClick={() => onToggle(product)}
              disabled={!product.available}
              aria-label={
                selected
                  ? `Remove ${product.name} from cart`
                  : `Add ${product.name} to cart`
              }
              aria-pressed={selected}
              className={`inline-flex flex-1 items-center justify-center gap-2 rounded-xl px-3 py-2.5 text-xs font-extrabold transition ${
                selected
                  ? "bg-leaf text-white"
                  : "border border-leaf/25 bg-white text-leaf hover:bg-leaf hover:text-white disabled:cursor-not-allowed disabled:border-black/10 disabled:text-ink/30 disabled:hover:bg-white"
              }`}
            >
              {selected ? <X size={15} /> : <ShoppingCart size={15} />}
              {selected ? "Remove" : "Add to cart"}
            </button>
            <button
              type="button"
              onClick={() => onAlternatives(product)}
              aria-label={`View alternatives for ${product.name}`}
              className="rounded-xl border border-black/[0.08] p-2.5 text-ink/50 hover:border-leaf/20 hover:bg-mist hover:text-leaf"
            >
              <RefreshCw size={16} />
            </button>
          </div>
        </div>
      </div>
    </article>
  );
}
