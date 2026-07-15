import { BadgeCheck, Clock3, Crown, Leaf } from "lucide-react";

import type { Bundle, Product } from "@/features/concierge/types";

const bundleIcons = {
  fastest_delivery: Clock3,
  premium: Crown,
  best_value: Leaf,
};

export function BundleComparison({
  bundles,
  products,
  selected,
  onSelect,
}: {
  bundles: Bundle[];
  products: Product[];
  selected: Bundle | null;
  onSelect: (bundle: Bundle) => void;
}) {
  const productMap = new Map(products.map((product) => [product.id, product]));

  return (
    <section aria-labelledby="bundles-title" className="mt-8">
      <div className="mb-4 flex items-end justify-between">
        <div>
          <p className="text-xs font-bold uppercase tracking-[0.16em] text-leaf">
            Concierge picks
          </p>
          <h2 id="bundles-title" className="font-display text-2xl font-semibold">
            Compare complete bundles
          </h2>
        </div>
        <span className="hidden text-sm text-ink/50 sm:block">
          Optimized for fit, value &amp; delivery
        </span>
      </div>
      <div className="grid gap-3 lg:grid-cols-3">
        {bundles.map((bundle) => {
          const Icon =
            bundleIcons[bundle.strategy as keyof typeof bundleIcons] ?? BadgeCheck;
          const active = selected?.id === bundle.id;
          return (
            <button
              key={bundle.id}
              type="button"
              onClick={() => onSelect(bundle)}
              aria-pressed={active}
              className={`rounded-[1.3rem] border p-4 text-left transition ${
                active
                  ? "border-leaf bg-leaf text-white shadow-soft"
                  : "border-black/8 bg-white hover:border-leaf/40"
              }`}
            >
              <div className="flex items-start justify-between">
                <span
                  className={`rounded-xl p-2 ${active ? "bg-white/15" : "bg-mist text-leaf"}`}
                >
                  <Icon size={19} />
                </span>
                <span className={`text-xs font-bold ${active ? "text-lime" : "text-leaf"}`}>
                  {bundle.score}% match
                </span>
              </div>
              <h3 className="mt-4 text-lg font-bold">{bundle.name}</h3>
              <ul className={`mt-2 space-y-1 text-sm ${active ? "text-white/75" : "text-ink/55"}`}>
                {bundle.product_ids.map((id) => (
                  <li key={id}>• {productMap.get(id)?.name ?? id}</li>
                ))}
              </ul>
              <div className="mt-5 flex items-end justify-between">
                <div>
                  <p className={`text-[11px] ${active ? "text-white/55" : "text-ink/40"}`}>
                    Bundle total
                  </p>
                  <p className="text-xl font-extrabold">
                    Rs. {bundle.total.toLocaleString()}
                  </p>
                </div>
                <span className={`text-xs ${active ? "text-lime" : "text-leaf"}`}>
                  {bundle.delivery_label}
                </span>
              </div>
            </button>
          );
        })}
      </div>
    </section>
  );
}

