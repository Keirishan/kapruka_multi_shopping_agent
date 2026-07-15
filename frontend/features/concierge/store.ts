import { create } from "zustand";

import type {
  AgentEvent,
  Bundle,
  ChatMessage,
  ChatResponse,
  CheckoutResult,
  DeliveryQuote,
  Language,
  Product,
} from "./types";

interface ConciergeStore {
  sessionId: string;
  language: Language;
  messages: ChatMessage[];
  result: ChatResponse | null;
  selectedBundle: Bundle | null;
  selectedProductIds: string[];
  cartItems: Product[];
  cartQuantities: Record<string, number>;
  checkout: CheckoutResult | null;
  initializeSession: () => void;
  resetSession: () => void;
  hydrateMessages: (messages: Array<Pick<ChatMessage, "role" | "content">>) => void;
  hydrateCart: (items: Product[], quantities: Record<string, number>) => void;
  setLanguage: (language: Language) => void;
  addMessage: (message: ChatMessage) => void;
  setResult: (result: ChatResponse) => void;
  selectBundle: (bundle: Bundle) => void;
  toggleProduct: (product: Product) => void;
  setCartQuantity: (productId: string, quantity: number) => void;
  setDeliveryQuote: (
    quote: DeliveryQuote,
    location: string,
    requestedDate: string,
  ) => void;
  setCheckout: (checkout: CheckoutResult) => void;
  appendAgentEvent: (event: AgentEvent) => void;
}

export const useConciergeStore = create<ConciergeStore>((set) => ({
  sessionId: "",
  language: "auto",
  messages: [
    {
      id: "welcome",
      role: "assistant",
      content:
        "Ayubowan! Tell me who you’re shopping for, what matters, your budget, and when it should arrive.",
    },
  ],
  result: null,
  selectedBundle: null,
  selectedProductIds: [],
  cartItems: [],
  cartQuantities: {},
  checkout: null,
  initializeSession: () => {
    const storageKey = "kapruka-concierge-session";
    const existing = window.localStorage.getItem(storageKey);
    const sessionId = existing || window.crypto.randomUUID();
    if (!existing) window.localStorage.setItem(storageKey, sessionId);
    set({ sessionId });
  },
  resetSession: () => {
    const sessionId = window.crypto.randomUUID();
    window.localStorage.setItem("kapruka-concierge-session", sessionId);
    set({
      sessionId,
      messages: [
        {
          id: "welcome",
          role: "assistant",
          content:
            "Ayubowan! Tell me who you’re shopping for, what matters, your budget, and when it should arrive.",
        },
      ],
      result: null,
      selectedBundle: null,
      selectedProductIds: [],
      cartItems: [],
      cartQuantities: {},
      checkout: null,
    });
  },
  hydrateMessages: (messages) =>
    set((state) => ({
      messages:
        messages.length > 0
          ? messages.map((message, index) => ({
              ...message,
              id: `history-${index}`,
            }))
          : state.messages,
    })),
  hydrateCart: (cartItems, cartQuantities) =>
    set({
      cartItems,
      cartQuantities,
      selectedProductIds: cartItems.map((item) => item.id),
    }),
  setLanguage: (language) => set({ language }),
  addMessage: (message) =>
    set((state) => ({ messages: [...state.messages, message] })),
  setResult: (result) =>
    set((state) => {
      const cartItems =
        state.cartItems.length > 0
          ? state.cartItems
          : result.context.cart_items ?? [];
      return {
        result,
        selectedBundle: null,
        cartItems,
        cartQuantities: {
          ...result.context.cart_quantities,
          ...state.cartQuantities,
        },
        selectedProductIds: cartItems.map((item) => item.id),
        checkout: result.checkout ?? null,
      };
    }),
  selectBundle: (selectedBundle) =>
    set((state) => {
      const productMap = new Map(
        state.result?.recommendations.map((product) => [product.id, product]) ?? [],
      );
      const cartMap = new Map(state.cartItems.map((product) => [product.id, product]));
      selectedBundle.product_ids.forEach((id) => {
        const product = productMap.get(id);
        if (product) cartMap.set(id, product);
      });
      const cartItems = [...cartMap.values()];
      return {
        selectedBundle,
        cartItems,
        cartQuantities: cartItems.reduce(
          (quantities, item) => ({
            ...quantities,
            [item.id]: state.cartQuantities[item.id] ?? 1,
          }),
          {} as Record<string, number>,
        ),
        selectedProductIds: cartItems.map((item) => item.id),
        checkout: null,
      };
    }),
  toggleProduct: (product) =>
    set((state) => {
      const selected = state.cartItems.some((item) => item.id === product.id);
      const cartItems = selected
        ? state.cartItems.filter((item) => item.id !== product.id)
        : [...state.cartItems, product];
      return {
        cartItems,
        cartQuantities: selected
          ? Object.fromEntries(
              Object.entries(state.cartQuantities).filter(([id]) => id !== product.id),
            )
          : { ...state.cartQuantities, [product.id]: 1 },
        selectedProductIds: cartItems.map((item) => item.id),
        selectedBundle: null,
        checkout: null,
      };
    }),
  setCartQuantity: (productId, quantity) =>
    set((state) => ({
      cartQuantities: {
        ...state.cartQuantities,
        [productId]: Math.max(1, Math.min(99, quantity)),
      },
    })),
  setDeliveryQuote: (quote, location, requestedDate) =>
    set((state) => ({
      result: state.result
        ? {
            ...state.result,
            delivery_quote: quote,
            context: {
              ...state.result.context,
              delivery_location: location,
              delivery_date: requestedDate,
            },
            bundles: state.result.bundles.map((bundle) => ({
              ...bundle,
              delivery_label: quote.estimated_date,
            })),
          }
        : null,
      selectedBundle: state.selectedBundle
        ? {
            ...state.selectedBundle,
            delivery_label: quote.estimated_date,
          }
        : null,
      checkout: null,
    })),
  setCheckout: (checkout) => set({ checkout }),
  appendAgentEvent: (event) =>
    set((state) => ({
      result: state.result
        ? {
            ...state.result,
            agent_events: [...state.result.agent_events, event],
          }
        : null,
    })),
}));
