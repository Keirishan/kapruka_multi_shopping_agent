import {
  ArrowRight,
  Building2,
  CakeSlice,
  Check,
  Gift,
  HeartHandshake,
  Languages,
  LockKeyhole,
  MapPinned,
  PackageCheck,
  Search,
  ShoppingBag,
  Sparkles,
  Truck,
} from "lucide-react";
import Link from "next/link";

import { CommerceHeader } from "@/components/CommerceHeader";
import { SiteFooter } from "@/components/SiteFooter";

const journeys = [
  {
    icon: Gift,
    title: "Find the perfect gift",
    text: "Tell us the person, occasion, and budget. AI does the thoughtful matching.",
    href: "/concierge?prompt=gift",
    accent: "bg-[#edf8ef] text-leaf",
  },
  {
    icon: ShoppingBag,
    title: "Shop for yourself",
    text: "Search across live Kapruka products and compare the best options.",
    href: "/gift-finder",
    accent: "bg-[#fff5e9] text-orange-600",
  },
  {
    icon: Truck,
    title: "Plan a delivery",
    text: "Check location, timing, and cost before you commit to checkout.",
    href: "/concierge?prompt=delivery",
    accent: "bg-[#edf6ff] text-sky-700",
  },
  {
    icon: Building2,
    title: "Corporate & bulk",
    text: "Build recipient-aware gifting plans for teams, clients, and events.",
    href: "/corporate-gifts",
    accent: "bg-[#f5efff] text-violet-700",
  },
];

const prompts = [
  { icon: CakeSlice, text: "Birthday gifts under LKR 5,000" },
  { icon: HeartHandshake, text: "A thoughtful gift for Amma" },
  { icon: MapPinned, text: "Deliver groceries to Kandy" },
];

export default function Home() {
  return (
    <main className="min-h-screen bg-[#fbfcfa]">
      <CommerceHeader />

      <section className="premium-grid relative isolate overflow-hidden border-b border-black/[0.05]">
        <div className="absolute -left-36 top-24 h-96 w-96 rounded-full bg-orange-100/70 blur-3xl" />
        <div className="absolute -right-20 top-6 h-[30rem] w-[30rem] rounded-full bg-green-100/80 blur-3xl" />
        <div className="relative mx-auto grid min-h-[620px] max-w-[1450px] items-center gap-12 px-5 py-16 sm:px-8 lg:grid-cols-[1.03fr_.97fr] lg:px-12 lg:py-20">
          <div>
            <div className="inline-flex items-center gap-2 rounded-full border border-leaf/15 bg-white/80 px-4 py-2 text-xs font-bold text-leaf shadow-sm backdrop-blur">
              <Sparkles size={14} />
              Your AI shopping concierge for Sri Lanka
            </div>
            <h1 className="mt-7 max-w-3xl text-5xl font-black leading-[0.98] tracking-[-0.055em] text-ink sm:text-6xl lg:text-[4.7rem]">
              Thoughtful shopping,
              <span className="block text-leaf">without the guesswork.</span>
            </h1>
            <p className="mt-6 max-w-xl text-lg leading-8 text-ink/60">
              Discover live Kapruka products, compare meaningful options, build
              a cart across conversations, and validate delivery before secure
              checkout—all with one multilingual concierge.
            </p>
            <div className="mt-8 flex flex-col gap-3 sm:flex-row">
              <Link
                href="/concierge"
                className="inline-flex items-center justify-center gap-2 rounded-full bg-leaf px-7 py-4 text-sm font-bold text-white shadow-[0_15px_35px_rgba(15,111,64,.24)] transition hover:-translate-y-0.5 hover:bg-[#0a5932]"
              >
                <Sparkles size={17} /> Start shopping with AI
                <ArrowRight size={17} />
              </Link>
              <Link
                href="/gift-finder"
                className="inline-flex items-center justify-center gap-2 rounded-full border border-black/10 bg-white px-7 py-4 text-sm font-bold text-ink shadow-sm hover:border-leaf/25 hover:text-leaf"
              >
                <Search size={17} /> Explore gift ideas
              </Link>
            </div>
            <div className="mt-8 flex flex-wrap gap-x-6 gap-y-3 text-xs font-semibold text-ink/55">
              <span className="inline-flex items-center gap-2">
                <Check size={15} className="text-leaf" /> Live product availability
              </span>
              <span className="inline-flex items-center gap-2">
                <Check size={15} className="text-leaf" /> English, Sinhala & Tamil
              </span>
              <span className="inline-flex items-center gap-2">
                <Check size={15} className="text-leaf" /> Explicit checkout only
              </span>
            </div>
          </div>

          <div className="relative">
            <div className="absolute -left-7 top-12 hidden rounded-2xl border border-black/[0.06] bg-white p-4 shadow-card sm:block">
              <p className="text-[10px] font-bold uppercase tracking-[0.13em] text-ink/40">
                Popular right now
              </p>
              <div className="mt-3 flex gap-2 text-3xl">
                <span>💐</span><span>🎂</span><span>🎁</span>
              </div>
            </div>
            <div className="rounded-[2.1rem] border border-white/90 bg-white/90 p-4 shadow-[0_30px_90px_rgba(29,75,46,.16)] backdrop-blur sm:p-6">
              <div className="flex items-center gap-3 border-b border-black/[0.06] pb-5">
                <span className="flex h-11 w-11 items-center justify-center rounded-2xl bg-leaf text-white shadow-lg">
                  <Sparkles size={20} />
                </span>
                <div>
                  <h2 className="font-black">Kapruka AI</h2>
                  <p className="flex items-center gap-1.5 text-xs text-ink/45">
                    <i className="h-2 w-2 rounded-full bg-emerald-500" /> Online and ready to help
                  </p>
                </div>
                <span className="ml-auto rounded-full bg-green-50 px-3 py-1.5 text-[10px] font-bold text-leaf">
                  MULTILINGUAL
                </span>
              </div>
              <div className="py-6">
                <div className="max-w-[88%] rounded-2xl rounded-tl-sm bg-mist p-4 text-sm leading-6 text-ink/75">
                  Ayubowan! Tell me who you&apos;re shopping for, what matters,
                  your budget, and when it should arrive.
                </div>
                <p className="mb-3 mt-6 text-xs font-bold uppercase tracking-[0.14em] text-ink/35">
                  Try asking
                </p>
                <div className="space-y-2">
                  {prompts.map(({ icon: Icon, text }) => (
                    <Link
                      key={text}
                      href={`/concierge?prompt=${encodeURIComponent(text)}`}
                      className="group flex items-center gap-3 rounded-2xl border border-black/[0.06] bg-white p-3 text-sm font-semibold shadow-sm hover:border-leaf/20 hover:bg-green-50/40"
                    >
                      <span className="rounded-xl bg-mist p-2 text-leaf">
                        <Icon size={16} />
                      </span>
                      {text}
                      <ArrowRight
                        size={15}
                        className="ml-auto text-ink/25 transition group-hover:translate-x-0.5 group-hover:text-leaf"
                      />
                    </Link>
                  ))}
                </div>
              </div>
              <Link
                href="/concierge"
                className="flex items-center rounded-2xl border border-black/[0.07] bg-[#fbfcfa] p-2 pl-4 text-sm text-ink/35 focus-within:border-leaf"
              >
                Ask for gifts, groceries, delivery…
                <span className="ml-auto rounded-xl bg-leaf p-3 text-white">
                  <ArrowRight size={17} />
                </span>
              </Link>
            </div>
            <div className="absolute -bottom-7 -right-5 hidden w-52 rounded-2xl border border-black/[0.06] bg-white p-4 shadow-card sm:block">
              <div className="flex items-center gap-3">
                <span className="rounded-xl bg-green-50 p-2 text-leaf">
                  <Truck size={19} />
                </span>
                <div>
                  <p className="text-sm font-black">Islandwide delivery</p>
                  <p className="text-[11px] text-ink/45">Validated before checkout</p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      <section className="mx-auto max-w-[1450px] px-5 py-16 sm:px-8 lg:px-12">
        <div className="mx-auto max-w-2xl text-center">
          <p className="text-xs font-bold uppercase tracking-[0.18em] text-leaf">
            One concierge, every shopping journey
          </p>
          <h2 className="mt-3 text-3xl font-black tracking-[-0.035em] sm:text-4xl">
            Start with what you need—not a catalogue.
          </h2>
          <p className="mt-4 text-ink/55">
            AI understands the occasion and constraints, then helps you move
            naturally from discovery to delivery and secure checkout.
          </p>
        </div>
        <div className="mt-10 grid gap-4 md:grid-cols-2 xl:grid-cols-4">
          {journeys.map(({ icon: Icon, title, text, href, accent }) => (
            <Link
              key={title}
              href={href}
              className="group rounded-[1.7rem] border border-black/[0.06] bg-white p-6 shadow-card transition hover:-translate-y-1 hover:border-leaf/20 hover:shadow-soft"
            >
              <span className={`inline-flex rounded-2xl p-3 ${accent}`}>
                <Icon size={22} />
              </span>
              <h3 className="mt-5 text-lg font-black">{title}</h3>
              <p className="mt-2 min-h-16 text-sm leading-6 text-ink/50">{text}</p>
              <span className="mt-5 inline-flex items-center gap-2 text-sm font-bold text-leaf">
                Get started <ArrowRight size={15} className="transition group-hover:translate-x-1" />
              </span>
            </Link>
          ))}
        </div>
      </section>

      <section className="border-y border-black/[0.05] bg-white">
        <div className="mx-auto grid max-w-[1450px] gap-4 px-5 py-7 sm:grid-cols-2 sm:px-8 lg:grid-cols-4 lg:px-12">
          {[
            [LockKeyhole, "Secure by design", "Validated inputs and explicit checkout"],
            [Truck, "Delivery guidance", "Location and date checked before checkout"],
            [Languages, "Made for Sri Lanka", "English, Sinhala, Tamil and mixed language"],
            [PackageCheck, "Order visibility", "Track the latest status after checkout"],
          ].map(([Icon, title, text]) => {
            const ItemIcon = Icon as typeof LockKeyhole;
            return (
              <div key={String(title)} className="flex items-center gap-3 p-3">
                <span className="rounded-2xl bg-green-50 p-3 text-leaf">
                  <ItemIcon size={20} />
                </span>
                <div>
                  <p className="text-sm font-black">{String(title)}</p>
                  <p className="mt-0.5 text-xs text-ink/45">{String(text)}</p>
                </div>
              </div>
            );
          })}
        </div>
      </section>

      <SiteFooter />
    </main>
  );
}
