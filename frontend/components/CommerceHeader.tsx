"use client";

import { MessageCircle, ShoppingCart, Sparkles } from "lucide-react";
import Link from "next/link";

export function BrandMark() {
  return (
    <Link href="/" className="group flex items-center gap-2.5" aria-label="Kapruka AI home">
      <span className="relative flex h-10 w-10 items-center justify-center rounded-2xl bg-leaf text-lg font-black text-white shadow-[0_8px_20px_rgba(15,111,64,.2)]">
        K
        <Sparkles
          size={12}
          className="absolute -right-1 -top-1 rounded-full bg-orange-500 p-0.5 text-white"
        />
      </span>
      <span>
        <span className="block text-xl font-black leading-none tracking-[-0.04em] text-[#0c5f37]">
          Kapruka <span className="text-orange-500">AI</span>
        </span>
        <span className="mt-1 hidden text-[8px] font-bold uppercase tracking-[0.18em] text-ink/45 sm:block">
          Thoughtful shopping, made simple
        </span>
      </span>
    </Link>
  );
}

export function CommerceHeader({
  cartCount = 0,
  onCart,
}: {
  cartCount?: number;
  onCart?: () => void;
}) {
  const cartClass =
    "relative inline-flex items-center gap-2 rounded-full border border-black/[0.07] bg-white px-3 py-2 text-sm font-bold text-ink/70 shadow-sm transition hover:border-leaf/25 hover:text-leaf";

  return (
    <header className="sticky top-0 z-40 border-b border-black/[0.06] bg-white/95 backdrop-blur-xl">
      <div className="mx-auto flex h-[72px] max-w-[1440px] items-center gap-3 px-4 sm:px-6 lg:px-8">
        <BrandMark />
        <div className="ml-auto flex items-center gap-2">
          <Link
            href="/concierge"
            className="inline-flex items-center gap-2 rounded-full bg-green-50 px-4 py-2.5 text-sm font-bold text-leaf transition hover:bg-leaf hover:text-white"
          >
            <MessageCircle size={17} />
            <span className="hidden sm:inline">Chat with Kapruka AI</span>
            <span className="sm:hidden">Chat</span>
          </Link>
          {onCart ? (
            <button
              type="button"
              onClick={onCart}
              aria-label={`Open cart with ${cartCount} items`}
              className={cartClass}
            >
              <ShoppingCart size={18} />
              <span className="hidden sm:inline">Cart</span>
              {cartCount > 0 && (
                <span className="flex h-5 min-w-5 items-center justify-center rounded-full bg-orange-500 px-1 text-[10px] text-white">
                  {cartCount}
                </span>
              )}
            </button>
          ) : (
            <Link
              href="/concierge?cart=open"
              aria-label="Open shopping cart"
              className={cartClass}
            >
              <ShoppingCart size={18} />
              <span className="hidden sm:inline">Cart</span>
            </Link>
          )}
        </div>
      </div>
    </header>
  );
}
