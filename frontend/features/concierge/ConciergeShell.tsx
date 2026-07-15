"use client";

import { useMutation } from "@tanstack/react-query";
import {
  ArrowUp,
  Bot,
  ChevronDown,
  Gift,
  Heart,
  Languages,
  MapPin,
  MessageCirclePlus,
  PackageCheck,
  ShoppingCart,
  ShoppingBag,
  Sparkles,
  Trash2,
  Truck,
  WalletCards,
  X,
} from "lucide-react";
import { FormEvent, useEffect, useRef, useState } from "react";

import { BundleComparison } from "@/components/BundleComparison";
import { CommerceHeader } from "@/components/CommerceHeader";
import { ProductCard } from "@/components/ProductCard";
import { SiteFooter } from "@/components/SiteFooter";

import {
  createCheckout,
  getSessionHistory,
  getSessionCart,
  requestDeliveryQuote,
  sendChat,
  updateCartQuantity,
  updateProductSelection,
} from "./api";
import { useConciergeStore } from "./store";
import type { AgentEvent, Bundle, Language, Product } from "./types";

const quickPrompts = [
  {
    icon: "🎂",
    label: "Birthday for Amma",
    prompt:
      "Amma birthday ekata Rs. 20,000 wage gift ekak Colombo walata yawanna one.",
  },
  {
    icon: "🛒",
    label: "Groceries to parents",
    prompt: "Need groceries delivered to my parents in Kandy tomorrow.",
  },
  {
    icon: "🏢",
    label: "Corporate Avurudu",
    prompt: "We need New Year gifts for 50 employees.",
  },
  {
    icon: "📦",
    label: "Track an order",
    prompt: "Track order KP123456.",
  },
];

const languages: { value: Language; label: string }[] = [
  { value: "auto", label: "Auto detect" },
  { value: "english", label: "English" },
  { value: "sinhala", label: "සිංහල" },
  { value: "tamil", label: "தமிழ்" },
  { value: "singlish", label: "Singlish" },
  { value: "thanglish", label: "Thanglish" },
];

const PRODUCT_PAGE_SIZE = 8;

export function ConciergeShell() {
  const {
    sessionId,
    language,
    messages,
    result,
    selectedBundle,
    selectedProductIds,
    cartItems,
    cartQuantities,
    initializeSession,
    resetSession,
    hydrateMessages,
    hydrateCart,
    setLanguage,
    addMessage,
    setResult,
    selectBundle,
    toggleProduct,
    setCartQuantity,
    setDeliveryQuote,
    setCheckout,
    appendAgentEvent,
  } = useConciergeStore();
  const [input, setInput] = useState("");
  const [cartOpen, setCartOpen] = useState(false);
  const [visibleProductCount, setVisibleProductCount] =
    useState(PRODUCT_PAGE_SIZE);
  const endRef = useRef<HTMLDivElement>(null);
  const historyLoaded = useRef(false);
  const cartLoaded = useRef(false);
  const queryHandled = useRef(false);

  useEffect(() => {
    initializeSession();
  }, [initializeSession]);

  useEffect(() => {
    if (!sessionId || historyLoaded.current) return;
    historyLoaded.current = true;
    void getSessionHistory(sessionId)
      .then((history) => hydrateMessages(history.messages))
      .catch(() => {
        historyLoaded.current = false;
      });
  }, [hydrateMessages, sessionId]);

  useEffect(() => {
    if (!sessionId || cartLoaded.current) return;
    cartLoaded.current = true;
    void getSessionCart(sessionId)
      .then((cart) => hydrateCart(cart.items, cart.quantities))
      .catch(() => {
        cartLoaded.current = false;
      });
  }, [hydrateCart, sessionId]);

  useEffect(() => {
    setVisibleProductCount(PRODUCT_PAGE_SIZE);
  }, [result?.conversation_id]);

  const chatMutation = useMutation({
    mutationFn: sendChat,
    onSuccess: (data) => {
      setResult(data);
      addMessage({
        id: data.conversation_id,
        role: "assistant",
        content: data.response,
      });
    },
    onError: (error: Error) => {
      addMessage({
        id: `error-${Date.now()}`,
        role: "assistant",
        content: error.message,
      });
    },
  });

  const checkoutMutation = useMutation({
    mutationFn: createCheckout,
    onSuccess: (data) => {
      setCheckout(data);
      appendAgentEvent({
        agent: "checkout",
        label: "Checkout Agent",
        status: "completed",
        detail: "MCP created guest checkout and a click-to-pay link.",
        duration_ms: 0,
        tool: "create_guest_checkout + generate_click_to_pay",
        timestamp: new Date().toISOString(),
      });
    },
  });

  const deliveryMutation = useMutation({
    mutationFn: requestDeliveryQuote,
    onSuccess: (quote, variables) => {
      setDeliveryQuote(quote, variables.location, variables.requestedDate);
    },
  });

  useEffect(() => {
    if (!sessionId || queryHandled.current) return;
    queryHandled.current = true;
    const parameters = new URLSearchParams(window.location.search);
    if (parameters.get("cart") === "open") {
      setCartOpen(true);
    }
    const rawPrompt = parameters.get("prompt");
    if (!rawPrompt) return;
    const promptAliases: Record<string, string> = {
      gift: "Show me thoughtful gift items.",
      delivery: "Help me find products with reliable delivery options.",
      "same-day": "Show me products available for same-day delivery.",
    };
    const prompt = promptAliases[rawPrompt] ?? rawPrompt;
    addMessage({ id: `user-${Date.now()}`, role: "user", content: prompt });
    chatMutation.mutate({ sessionId, message: prompt, language });
  }, [addMessage, chatMutation, language, sessionId]);

  useEffect(() => {
    if (messages.length > 1 || chatMutation.isPending) {
      endRef.current?.scrollIntoView({ behavior: "smooth" });
    }
  }, [messages.length, chatMutation.isPending]);

  function submit(message = input) {
    const clean = message.trim();
    if (!clean || !sessionId || chatMutation.isPending) return;
    addMessage({ id: `user-${Date.now()}`, role: "user", content: clean });
    setInput("");
    chatMutation.mutate({ sessionId, message: clean, language });
  }

  function onSubmit(event: FormEvent) {
    event.preventDefault();
    submit();
  }

  function beginCheckout(details: {
    recipientName: string;
    recipientPhone: string;
    deliveryAddress: string;
    deliveryLocation: string;
    deliveryDate: string;
  }) {
    if (cartItems.length === 0 || !result) return;
    checkoutMutation.mutate({
      sessionId,
      idempotencyKey: window.crypto.randomUUID(),
      productIds: cartItems.flatMap((item) =>
        Array.from({ length: cartQuantities[item.id] ?? 1 }, () => item.id),
      ),
      recipient: {
        ...result.context.recipient,
        name: details.recipientName,
        phone: details.recipientPhone,
        location: details.deliveryLocation,
      },
      deliveryAddress: details.deliveryAddress,
      deliveryDate: details.deliveryDate,
      giftMessage: result.context.occasion
        ? `Warm wishes for your ${result.context.occasion}!`
        : undefined,
    });
  }

  function checkDelivery(details: {
    deliveryLocation: string;
    deliveryDate: string;
  }) {
    if (cartItems.length === 0) return;
    deliveryMutation.mutate({
      sessionId,
      productIds: cartItems.flatMap((item) =>
        Array.from({ length: cartQuantities[item.id] ?? 1 }, () => item.id),
      ),
      location: details.deliveryLocation,
      requestedDate: details.deliveryDate,
    });
  }

  function persistSelection(product: Product, selected: boolean) {
    void updateProductSelection({
      sessionId,
      product,
      selected,
    }).catch((error: Error) => {
      addMessage({
        id: `selection-error-${Date.now()}`,
        role: "assistant",
        content: `Your selection is visible, but it could not be saved yet: ${error.message}`,
      });
    });
  }

  function onToggleProduct(product: Product) {
    const selected = !selectedProductIds.includes(product.id);
    toggleProduct(product);
    persistSelection(product, selected);
  }

  function onChangeQuantity(product: Product, quantity: number) {
    const nextQuantity = Math.max(1, Math.min(99, quantity));
    setCartQuantity(product.id, nextQuantity);
    void updateCartQuantity({
      sessionId,
      productId: product.id,
      quantity: nextQuantity,
    }).catch((error: Error) => {
      addMessage({
        id: `quantity-error-${Date.now()}`,
        role: "assistant",
        content: `The quantity changed on screen, but it could not be saved yet: ${error.message}`,
      });
    });
  }

  function onSelectBundle(bundle: Bundle) {
    const existingIds = new Set(selectedProductIds);
    selectBundle(bundle);
    result?.recommendations
      .filter(
        (product) =>
          bundle.product_ids.includes(product.id) && !existingIds.has(product.id),
      )
      .forEach((product) => persistSelection(product, true));
  }

  return (
    <main className="min-h-screen bg-[#f5f7f3]">
      <CommerceHeader
        cartCount={cartItems.length}
        onCart={() => setCartOpen(true)}
      />
      <section className="mx-auto min-h-[calc(100vh-72px)] w-full max-w-[1440px] border-x border-black/[0.05] bg-[#fbfcfa]">
          <div className="sticky top-[72px] z-30 flex min-h-16 items-center justify-between border-b border-black/[0.05] bg-white/95 px-4 backdrop-blur-xl sm:px-6 lg:px-8">
            <div>
              <h1 className="text-base font-black sm:text-lg">Kapruka AI Concierge</h1>
              <p className="mt-0.5 text-xs text-ink/45">
                Ask naturally. I can help you discover, compare, deliver, check out, or track an order.
              </p>
            </div>
            <div className="flex items-center gap-2">
              <label className="relative hidden sm:block">
                <Languages
                  size={15}
                  className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-ink/40"
                />
                <select
                  value={language}
                  onChange={(event) => setLanguage(event.target.value as Language)}
                  aria-label="Conversation language"
                  className="appearance-none rounded-full border border-black/10 bg-white py-2 pl-9 pr-8 text-xs font-bold"
                >
                  {languages.map((item) => (
                    <option key={item.value} value={item.value}>
                      {item.label}
                    </option>
                  ))}
                </select>
                <ChevronDown
                  size={13}
                  className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2"
                />
              </label>
              <button
                type="button"
                onClick={resetSession}
                className="inline-flex items-center gap-2 rounded-full border border-black/[0.07] px-3 py-2 text-xs font-bold text-ink/60 hover:bg-mist hover:text-leaf"
              >
                <MessageCirclePlus size={15} />
                <span className="hidden sm:inline">New chat</span>
              </button>
            </div>
          </div>
          {cartOpen && (
            <CartDrawer
              items={cartItems}
              quantities={cartQuantities}
              onClose={() => setCartOpen(false)}
              onRemove={onToggleProduct}
              onQuantity={onChangeQuantity}
            />
          )}

          <div className="mx-auto w-full max-w-6xl px-4 py-6 sm:px-7 lg:px-10 lg:py-9">
                  {messages.length <= 1 && !result && <Welcome onPrompt={submit} />}

                  <div className="space-y-5" aria-live="polite">
                    {messages.map((message, index) => (
                      <div
                        key={message.id}
                        className={`flex ${message.role === "user" ? "justify-end" : "justify-start"} ${
                          index === 0 && messages.length <= 1 ? "hidden" : ""
                        }`}
                      >
                        {message.role === "assistant" && (
                          <span className="mr-2 mt-1 hidden h-8 w-8 shrink-0 items-center justify-center rounded-full bg-leaf text-white sm:flex">
                            <Bot size={16} />
                          </span>
                        )}
                        <div
                          className={`max-w-[86%] rounded-[1.25rem] px-4 py-3 text-sm leading-relaxed sm:max-w-[75%] ${
                            message.role === "user"
                              ? "rounded-br-sm bg-ink text-white"
                              : "rounded-bl-sm border border-black/5 bg-white text-ink shadow-sm"
                          }`}
                        >
                          {message.content}
                        </div>
                      </div>
                    ))}
                    {chatMutation.isPending && (
                      <div className="flex items-center gap-2 text-sm text-ink/45">
                        <span className="flex h-8 w-8 items-center justify-center rounded-full bg-leaf text-white">
                          <Sparkles size={15} />
                        </span>
                        <span className="flex gap-1 rounded-full bg-white px-4 py-3 shadow-sm">
                          <i className="thinking-dot h-1.5 w-1.5 rounded-full bg-leaf" />
                          <i className="thinking-dot h-1.5 w-1.5 rounded-full bg-leaf" />
                          <i className="thinking-dot h-1.5 w-1.5 rounded-full bg-leaf" />
                        </span>
                        <span>Finding the best options for you</span>
                      </div>
                    )}
                  </div>

                  {result && !result.tracking && (
                    <div className="mt-8">
                      <ContextStrip />
                      <AgentActivity events={result.agent_events} />
                      {result.recommendations.length > 0 && (
                        <section className="mt-7" aria-labelledby="recommendations-title">
                          <div className="mb-4 flex items-end justify-between">
                            <div>
                              <p className="text-xs font-bold uppercase tracking-[0.16em] text-leaf">
                                From Kapruka
                              </p>
                              <h2
                                id="recommendations-title"
                                className="font-display text-2xl font-semibold"
                              >
                                Chosen for this moment
                              </h2>
                            </div>
                            <span className="text-xs text-ink/45">
                              Showing{" "}
                              {Math.min(
                                visibleProductCount,
                                result.recommendations.length,
                              )}{" "}
                              of {result.recommendations.length} available matches
                            </span>
                          </div>
                          <div className="flex gap-3 overflow-x-auto pb-3">
                            {result.recommendations
                              .slice(0, visibleProductCount)
                              .map((product) => (
                              <ProductCard
                                key={product.id}
                                product={product}
                                selected={selectedProductIds.includes(product.id)}
                                onToggle={onToggleProduct}
                                onAlternatives={(item) =>
                                  submit(`Show me alternatives to ${item.name}`)
                                }
                              />
                              ))}
                          </div>
                          <div className="mt-3 flex justify-center gap-2">
                            {visibleProductCount < result.recommendations.length && (
                              <button
                                type="button"
                                onClick={() =>
                                  setVisibleProductCount((count) =>
                                    Math.min(
                                      count + PRODUCT_PAGE_SIZE,
                                      result.recommendations.length,
                                    ),
                                  )
                                }
                                className="rounded-full border border-leaf/20 bg-white px-5 py-2.5 text-sm font-bold text-leaf shadow-sm hover:bg-mist"
                              >
                                Show more products
                              </button>
                            )}
                            {visibleProductCount > PRODUCT_PAGE_SIZE && (
                              <button
                                type="button"
                                onClick={() =>
                                  setVisibleProductCount(PRODUCT_PAGE_SIZE)
                                }
                                className="rounded-full px-4 py-2.5 text-sm font-bold text-ink/50 hover:bg-mist"
                              >
                                Show fewer
                              </button>
                            )}
                          </div>
                        </section>
                      )}

                      {result.bundles.length > 0 && (
                        <BundleComparison
                          bundles={result.bundles}
                          products={result.recommendations}
                          selected={selectedBundle}
                          onSelect={onSelectBundle}
                        />
                      )}

                      <DeliveryAndCheckout
                        onCheckout={beginCheckout}
                        onCheckDelivery={checkDelivery}
                        checkingOut={checkoutMutation.isPending}
                        checkingDelivery={deliveryMutation.isPending}
                        error={checkoutMutation.error?.message}
                        deliveryError={deliveryMutation.error?.message}
                      />
                    </div>
                  )}

                  {result?.tracking && <TrackingTimeline />}
                  <div ref={endRef} />
                </div>

              <div className="sticky bottom-0 border-t border-black/5 bg-white/95 px-4 py-3 backdrop-blur-xl sm:px-7">
                <form
                  onSubmit={onSubmit}
                  className="mx-auto flex max-w-5xl items-end gap-2 rounded-[1.4rem] border border-black/10 bg-[#f8faf6] p-2 focus-within:border-leaf/50 focus-within:ring-4 focus-within:ring-leaf/5"
                >
                  <button
                    type="button"
                    onClick={() => submit("Show me popular Kapruka products.")}
                    aria-label="Browse Kapruka products"
                    className="mb-0.5 rounded-full p-2.5 text-ink/45 hover:bg-white hover:text-leaf"
                  >
                    <ShoppingBag size={19} />
                  </button>
                  <textarea
                    rows={1}
                    value={input}
                    onChange={(event) => setInput(event.target.value)}
                    onKeyDown={(event) => {
                      if (event.key === "Enter" && !event.shiftKey) {
                        event.preventDefault();
                        submit();
                      }
                    }}
                    maxLength={2000}
                    placeholder="Ask about products, gifts, delivery, checkout, or tracking…"
                    className="max-h-32 min-h-10 flex-1 resize-none bg-transparent px-1 py-2 text-sm outline-none placeholder:text-ink/35"
                  />
                  <button
                    type="submit"
                    disabled={!input.trim() || chatMutation.isPending}
                    aria-label="Send message"
                    className="rounded-full bg-leaf p-3 text-white transition hover:bg-ink disabled:cursor-not-allowed disabled:opacity-35"
                  >
                    <ArrowUp size={18} />
                  </button>
                </form>
                <p className="mx-auto mt-2 max-w-5xl text-center text-[10px] text-ink/35">
                  Please review product, recipient, delivery, and payment details before checkout.
                </p>
              </div>
        </section>
      <SiteFooter />
    </main>
  );
}

function CartDrawer({
  items,
  quantities,
  onClose,
  onRemove,
  onQuantity,
}: {
  items: Product[];
  quantities: Record<string, number>;
  onClose: () => void;
  onRemove: (product: Product) => void;
  onQuantity: (product: Product, quantity: number) => void;
}) {
  const total = items.reduce(
    (sum, item) => sum + item.price * (quantities[item.id] ?? 1),
    0,
  );
  const totalUnits = items.reduce(
    (sum, item) => sum + (quantities[item.id] ?? 1),
    0,
  );
  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-black/30" role="dialog" aria-modal>
      <button
        type="button"
        aria-label="Close cart overlay"
        className="flex-1"
        onClick={onClose}
      />
      <aside className="flex h-full w-full max-w-md flex-col bg-white shadow-2xl">
        <div className="flex items-center justify-between border-b border-black/5 p-5">
          <div>
            <p className="text-xs font-bold uppercase tracking-[0.14em] text-leaf">
              Your cart
            </p>
            <h2 className="mt-1 text-xl font-extrabold">
              {totalUnits} item{totalUnits === 1 ? "" : "s"} in your cart
            </h2>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close cart"
            className="rounded-full p-2 hover:bg-mist"
          >
            <X size={20} />
          </button>
        </div>
        <div className="flex-1 space-y-3 overflow-y-auto p-5">
          {items.length === 0 ? (
            <div className="rounded-2xl bg-mist p-6 text-center">
              <ShoppingCart className="mx-auto text-leaf" size={24} />
              <p className="mt-3 font-bold">Your cart is empty</p>
              <p className="mt-1 text-sm text-ink/50">
                Add products from any category. They will remain here while you
                continue shopping.
              </p>
            </div>
          ) : (
            items.map((item) => (
              <article
                key={item.id}
                className="flex items-start gap-3 rounded-2xl border border-black/5 p-3"
              >
                <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl bg-mist">
                  <Gift className="text-leaf" size={19} />
                </div>
                <div className="min-w-0 flex-1">
                  <p className="line-clamp-2 text-sm font-bold">{item.name}</p>
                  <p className="mt-1 text-xs capitalize text-ink/45">
                    {item.category}
                  </p>
                  <p className="mt-1 text-sm font-extrabold">
                    Rs. {item.price.toLocaleString()}
                  </p>
                  <div className="mt-2 inline-flex items-center rounded-full border border-black/[0.08] bg-mist p-0.5">
                    <button
                      type="button"
                      onClick={() =>
                        onQuantity(item, Math.max(1, (quantities[item.id] ?? 1) - 1))
                      }
                      disabled={(quantities[item.id] ?? 1) <= 1}
                      className="flex h-7 w-7 items-center justify-center rounded-full text-sm font-bold hover:bg-white disabled:opacity-30"
                      aria-label={`Decrease quantity of ${item.name}`}
                    >
                      −
                    </button>
                    <span className="min-w-8 text-center text-xs font-black">
                      {quantities[item.id] ?? 1}
                    </span>
                    <button
                      type="button"
                      onClick={() =>
                        onQuantity(item, (quantities[item.id] ?? 1) + 1)
                      }
                      className="flex h-7 w-7 items-center justify-center rounded-full text-sm font-bold hover:bg-white"
                      aria-label={`Increase quantity of ${item.name}`}
                    >
                      +
                    </button>
                  </div>
                </div>
                <button
                  type="button"
                  onClick={() => onRemove(item)}
                  aria-label={`Remove ${item.name} from cart`}
                  className="rounded-full p-2 text-ink/40 hover:bg-red-50 hover:text-red-600"
                >
                  <Trash2 size={16} />
                </button>
              </article>
            ))
          )}
        </div>
        <div className="border-t border-black/5 p-5">
          <div className="flex items-center justify-between">
            <span className="text-sm text-ink/50">Cart total</span>
            <strong className="text-xl">Rs. {total.toLocaleString()}</strong>
          </div>
          <button
            type="button"
            disabled={items.length === 0}
            onClick={() => {
              onClose();
              document
                .getElementById("checkout-section")
                ?.scrollIntoView({ behavior: "smooth" });
            }}
            className="mt-4 w-full rounded-full bg-leaf px-5 py-3 text-sm font-bold text-white hover:bg-ink disabled:opacity-40"
          >
            Review delivery and checkout
          </button>
          <p className="mt-3 text-center text-xs text-ink/40">
            Nothing is ordered until you explicitly create and open checkout.
          </p>
        </div>
      </aside>
    </div>
  );
}

function Welcome({ onPrompt }: { onPrompt: (prompt: string) => void }) {
  return (
    <section className="mb-9 pt-2 sm:pt-6">
      <div className="inline-flex items-center gap-2 rounded-full border border-leaf/15 bg-green-50 px-3 py-1.5 text-xs font-bold text-leaf">
        <Sparkles size={13} />
        Life-event shopping, not keyword search
      </div>
      <h2 className="mt-5 max-w-3xl font-display text-4xl font-semibold leading-[1.04] sm:text-5xl lg:text-[3.65rem]">
        What would make today feel{" "}
        <span className="italic text-leaf">thoughtful?</span>
      </h2>
      <p className="mt-4 max-w-2xl text-base leading-relaxed text-ink/55">
        Share the person, the moment, your budget, or a delivery deadline. Your
        concierge will connect the dots.
      </p>
      <div className="mt-7 grid gap-2 sm:grid-cols-2">
        {quickPrompts.map((item) => (
          <button
            key={item.label}
            type="button"
            onClick={() => onPrompt(item.prompt)}
            className="group flex items-center gap-3 rounded-2xl border border-black/5 bg-white p-3 text-left shadow-sm transition hover:-translate-y-0.5 hover:border-leaf/20 hover:shadow-soft"
          >
            <span className="flex h-11 w-11 items-center justify-center rounded-xl bg-mist text-xl">
              {item.icon}
            </span>
            <div>
              <p className="text-sm font-bold">{item.label}</p>
              <p className="mt-0.5 line-clamp-1 text-xs text-ink/45">{item.prompt}</p>
            </div>
            <ArrowUp className="ml-auto rotate-45 text-ink/25 group-hover:text-leaf" size={16} />
          </button>
        ))}
      </div>
    </section>
  );
}

function ContextStrip() {
  const result = useConciergeStore((state) => state.result);
  if (!result) return null;
  const values = [
    { icon: Heart, label: "Recipient", value: result.context.recipient.relationship },
    { icon: Gift, label: "Occasion", value: result.context.occasion },
    {
      icon: WalletCards,
      label: "Budget",
      value: result.context.budget
        ? `Rs. ${result.context.budget.toLocaleString()}`
        : undefined,
    },
    { icon: MapPin, label: "Deliver to", value: result.context.delivery_location },
  ].filter((item) => item.value);
  return (
    <div className="flex flex-wrap gap-2">
      {values.map(({ icon: Icon, label, value }) => (
        <div
          key={label}
          className="flex items-center gap-2 rounded-full border border-black/5 bg-white px-3 py-2 text-xs shadow-sm"
        >
          <Icon size={13} className="text-leaf" />
          <span className="text-ink/40">{label}</span>
          <strong className="capitalize">{value}</strong>
        </div>
      ))}
    </div>
  );
}

function AgentActivity({ events }: { events: AgentEvent[] }) {
  if (events.length === 0) return null;
  return (
    <details className="mt-3 rounded-2xl border border-black/5 bg-white px-4 py-3 shadow-sm">
      <summary className="cursor-pointer text-xs font-bold uppercase tracking-[0.12em] text-leaf">
        Agent activity ({events.length})
      </summary>
      <ol className="mt-3 grid gap-2 sm:grid-cols-2">
        {events.map((event, index) => (
          <li
            key={`${event.agent}-${index}`}
            className="rounded-xl bg-mist px-3 py-2 text-xs"
          >
            <div className="flex items-center justify-between gap-2">
              <strong>{event.label}</strong>
              <span className="capitalize text-ink/45">{event.status}</span>
            </div>
            <p className="mt-1 leading-5 text-ink/55">{event.detail}</p>
          </li>
        ))}
      </ol>
    </details>
  );
}

function DeliveryAndCheckout({
  onCheckout,
  onCheckDelivery,
  checkingOut,
  checkingDelivery,
  error,
  deliveryError,
}: {
  onCheckout: (details: {
    recipientName: string;
    recipientPhone: string;
    deliveryAddress: string;
    deliveryLocation: string;
    deliveryDate: string;
  }) => void;
  onCheckDelivery: (details: {
    deliveryLocation: string;
    deliveryDate: string;
  }) => void;
  checkingOut: boolean;
  checkingDelivery: boolean;
  error?: string;
  deliveryError?: string;
}) {
  const { result, cartItems, cartQuantities, checkout } = useConciergeStore();
  const [recipientName, setRecipientName] = useState(
    result?.context.recipient.name ?? "",
  );
  const [recipientPhone, setRecipientPhone] = useState(
    result?.context.recipient.phone ?? "",
  );
  const [deliveryAddress, setDeliveryAddress] = useState("");
  const [deliveryLocation, setDeliveryLocation] = useState(
    result?.context.delivery_location ?? "",
  );
  const [deliveryDate, setDeliveryDate] = useState(
    result?.context.delivery_date ?? "",
  );
  if (!result || cartItems.length === 0) return null;
  const cartTotal = cartItems.reduce(
    (sum, item) => sum + item.price * (cartQuantities[item.id] ?? 1),
    0,
  );
  const cartUnits = cartItems.reduce(
    (sum, item) => sum + (cartQuantities[item.id] ?? 1),
    0,
  );
  const quote = result.delivery_quote;
  const validPhone = /^\+?[\d\s-]{9,16}$/.test(recipientPhone.trim());
  const completeDetails =
    recipientName.trim().length >= 2
    && validPhone
    && deliveryAddress.trim().length >= 5;
  const canCheckDelivery =
    deliveryLocation.trim().length >= 2 && Boolean(deliveryDate);
  const quoteMatchesInputs = Boolean(
    quote?.available
    && quote.estimated_date === deliveryDate
    && quote.location.toLowerCase() === deliveryLocation.trim().toLowerCase(),
  );
  const canCheckout = Boolean(quoteMatchesInputs && completeDetails);
  return (
    <section
      id="checkout-section"
      className="mt-6 scroll-mt-6 overflow-hidden rounded-[1.4rem] bg-ink text-white"
    >
      <div className="grid md:grid-cols-[1fr_auto]">
        <div className="p-5 sm:p-6">
          <div className="flex items-center gap-2 text-lime">
            <Truck size={18} />
            <p className="text-xs font-bold uppercase tracking-[0.16em]">
              Delivery intelligence
            </p>
          </div>
          {quote ? (
            <>
              <h2 className="mt-3 text-xl font-bold">
                {quote.available
                  ? `Delivery available on ${quote.estimated_date}`
                  : "Requested date is unavailable"}
              </h2>
              <p className="mt-1 text-sm text-white/60">
                {quote.available ? (
                  <>
                    {quote.location} · Rs. {quote.cost.toLocaleString()} delivery ·{" "}
                    {quote.confidence}% confidence
                  </>
                ) : (
                  <>
                    Kapruka’s next available date for {quote.location} is{" "}
                    {quote.estimated_date}. Ask me to use that date or provide another.
                  </>
                )}
              </p>
            </>
          ) : (
            <>
              <h2 className="mt-3 text-xl font-bold">Where should this arrive?</h2>
              <p className="mt-1 text-sm text-white/60">
                Enter the city or delivery zone and requested date in the form,
                then check availability with Kapruka.
              </p>
            </>
          )}
          <div className="mt-5 border-t border-white/10 pt-4">
            <p className="text-xs font-bold uppercase tracking-[0.14em] text-lime">
              What to do next
            </p>
            <ol className="mt-2 space-y-1 text-sm text-white/65">
              <li>1. Confirm the selected products or bundle.</li>
              <li>2. Enter recipient and full delivery details.</li>
              <li>3. Create the secure Kapruka checkout link.</li>
            </ol>
          </div>
        </div>
        <div className="flex min-w-[310px] flex-col justify-center border-t border-white/10 bg-white/5 p-5 md:border-l md:border-t-0">
          <p className="text-xs text-white/45">
            Cart · {cartUnits} item{cartUnits === 1 ? "" : "s"}
          </p>
          <p className="mt-1 text-2xl font-extrabold">
            Rs. {cartTotal.toLocaleString()}
          </p>
          {checkout ? (
            <a
              href={checkout.payment_url}
              target="_blank"
              rel="noreferrer"
              className="mt-3 rounded-full bg-lime px-4 py-2.5 text-center text-sm font-extrabold text-ink hover:bg-white"
            >
              Open secure payment
            </a>
          ) : (
            <>
              <div className="mt-4 rounded-2xl border border-lime/20 bg-black/10 p-3">
                <p className="text-xs font-bold uppercase tracking-[0.12em] text-lime">
                  First, check delivery
                </p>
                <label className="mt-3 block text-xs font-bold text-white/70">
                  Delivery city / zone
                  <input
                    value={deliveryLocation}
                    onChange={(event) => setDeliveryLocation(event.target.value)}
                    placeholder="e.g. Moratuwa or Colombo 04"
                    className="mt-1.5 w-full rounded-xl border border-white/15 bg-white/10 px-3 py-2.5 text-sm text-white outline-none placeholder:text-white/30 focus:border-lime"
                  />
                </label>
                <label className="mt-3 block text-xs font-bold text-white/70">
                  Requested delivery date
                  <input
                    type="date"
                    value={deliveryDate}
                    onChange={(event) => setDeliveryDate(event.target.value)}
                    className="mt-1.5 w-full rounded-xl border border-white/15 bg-white/10 px-3 py-2.5 text-sm text-white outline-none focus:border-lime"
                  />
                </label>
                <button
                  type="button"
                  disabled={!canCheckDelivery || checkingDelivery}
                  onClick={() =>
                    onCheckDelivery({
                      deliveryLocation: deliveryLocation.trim(),
                      deliveryDate,
                    })
                  }
                  className="mt-3 w-full rounded-full border border-lime/50 px-4 py-2.5 text-sm font-extrabold text-lime hover:bg-lime hover:text-ink disabled:cursor-not-allowed disabled:border-white/10 disabled:text-white/35"
                >
                  {checkingDelivery
                    ? "Checking Kapruka delivery…"
                    : quoteMatchesInputs
                      ? "Delivery date confirmed ✓"
                      : "Check delivery availability"}
                </button>
                {deliveryError && (
                  <p className="mt-2 text-xs text-red-200">{deliveryError}</p>
                )}
              </div>
              <label className="mt-4 text-xs font-bold text-white/70">
                Recipient name
                <input
                  value={recipientName}
                  onChange={(event) => setRecipientName(event.target.value)}
                  placeholder="e.g. Nadeesha Perera"
                  className="mt-1.5 w-full rounded-xl border border-white/15 bg-white/10 px-3 py-2.5 text-sm text-white outline-none placeholder:text-white/30 focus:border-lime"
                />
              </label>
              <label className="mt-3 text-xs font-bold text-white/70">
                Recipient phone
                <input
                  value={recipientPhone}
                  onChange={(event) => setRecipientPhone(event.target.value)}
                  placeholder="e.g. +94 77 123 4567"
                  inputMode="tel"
                  className="mt-1.5 w-full rounded-xl border border-white/15 bg-white/10 px-3 py-2.5 text-sm text-white outline-none placeholder:text-white/30 focus:border-lime"
                />
              </label>
              <label className="mt-3 text-xs font-bold text-white/70">
                Full delivery address
                <textarea
                  value={deliveryAddress}
                  onChange={(event) => setDeliveryAddress(event.target.value)}
                  placeholder="House number, street, Colombo 04"
                  rows={2}
                  className="mt-1.5 w-full resize-none rounded-xl border border-white/15 bg-white/10 px-3 py-2.5 text-sm text-white outline-none placeholder:text-white/30 focus:border-lime"
                />
              </label>
              <button
                type="button"
                disabled={!canCheckout || checkingOut}
                onClick={() =>
                  onCheckout({
                    recipientName: recipientName.trim(),
                    recipientPhone: recipientPhone.trim(),
                    deliveryAddress: deliveryAddress.trim(),
                    deliveryLocation: deliveryLocation.trim(),
                    deliveryDate,
                  })
                }
                className="mt-4 rounded-full bg-lime px-4 py-2.5 text-sm font-extrabold text-ink hover:bg-white disabled:cursor-not-allowed disabled:bg-white/15 disabled:text-white/60"
              >
                {checkingOut
                  ? "Creating secure checkout…"
                  : quoteMatchesInputs
                    ? completeDetails
                      ? "Create checkout link"
                      : "Complete recipient details"
                    : "Check delivery availability first"}
              </button>
              {!quoteMatchesInputs && (
                <p className="mt-2 text-xs text-amber-200">
                  Enter the delivery city and date, then run the delivery check above.
                </p>
              )}
              {recipientPhone && !validPhone && (
                <p className="mt-2 text-xs text-amber-200">
                  Enter a valid phone number with 9–16 digits.
                </p>
              )}
            </>
          )}
          {error && <p className="mt-2 text-xs text-red-200">{error}</p>}
        </div>
      </div>
    </section>
  );
}

function TrackingTimeline() {
  const tracking = useConciergeStore((state) => state.result?.tracking);
  if (!tracking) return null;
  return (
    <section className="mx-auto mt-9 max-w-2xl rounded-[1.5rem] border border-black/5 bg-white p-5 shadow-soft sm:p-7">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-xs font-bold uppercase tracking-[0.15em] text-leaf">
            Order {tracking.order_id}
          </p>
          <h2 className="mt-1 font-display text-3xl font-semibold capitalize">
            {tracking.status.replaceAll("_", " ")}
          </h2>
          <p className="mt-1 text-sm text-ink/50">
            {tracking.location} · ETA {tracking.eta}
          </p>
        </div>
        <span className="rounded-full bg-green-50 p-3 text-leaf">
          <PackageCheck size={24} />
        </span>
      </div>
      <ol className="mt-7">
        {tracking.timeline.map((event, index) => (
          <li key={event.status} className="relative flex gap-4 pb-6 last:pb-0">
            {index < tracking.timeline.length - 1 && (
              <span className="absolute left-[11px] top-6 h-[calc(100%-8px)] w-px bg-black/10" />
            )}
            <span
              className={`relative z-10 mt-0.5 h-6 w-6 rounded-full border-4 ${
                event.completed
                  ? "border-green-100 bg-leaf"
                  : "border-black/5 bg-white"
              }`}
            />
            <div>
              <p className={`text-sm font-bold ${event.completed ? "" : "text-ink/35"}`}>
                {event.label}
              </p>
              {event.occurred_at && (
                <p className="mt-0.5 text-xs text-ink/40">
                  {new Date(event.occurred_at).toLocaleString()}
                </p>
              )}
            </div>
          </li>
        ))}
      </ol>
    </section>
  );
}
