import { LockKeyhole, MessageCircle, Truck } from "lucide-react";
import Link from "next/link";

export function SiteFooter() {
  return (
    <footer className="border-t border-black/[0.06] bg-white">
      <div className="mx-auto flex max-w-[1440px] flex-col gap-5 px-5 py-6 sm:px-8 lg:flex-row lg:items-center lg:justify-between">
        <p className="text-xs leading-5 text-ink/45">
          © 2026 Kapruka AI Concierge. Thoughtful shopping and delivery assistance
          across Sri Lanka.
        </p>
        <div className="flex flex-wrap gap-x-5 gap-y-2 text-xs font-semibold text-ink/55">
          <span className="inline-flex items-center gap-1.5">
            <LockKeyhole size={14} className="text-leaf" /> Secure checkout
          </span>
          <span className="inline-flex items-center gap-1.5">
            <Truck size={14} className="text-leaf" /> Delivery guidance
          </span>
          <Link
            href="/concierge"
            className="inline-flex items-center gap-1.5 hover:text-leaf"
          >
            <MessageCircle size={14} className="text-leaf" /> Shopping help
          </Link>
        </div>
      </div>
    </footer>
  );
}
