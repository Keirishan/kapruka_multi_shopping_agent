import type {
  ChatResponse,
  CartResponse,
  CheckoutResult,
  DeliveryQuote,
  Language,
  Product,
  Recipient,
  SessionHistory,
} from "./types";

const API_URL =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";

async function parse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const payload = (await response.json().catch(() => null)) as
      | { message?: string }
      | null;
    throw new Error(payload?.message ?? "The concierge could not complete that request.");
  }
  return (await response.json()) as T;
}

export async function sendChat(input: {
  sessionId: string;
  message: string;
  language: Language;
}): Promise<ChatResponse> {
  const response = await fetch(`${API_URL}/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      session_id: input.sessionId,
      message: input.message,
      language: input.language,
    }),
  });
  return parse<ChatResponse>(response);
}

export async function createCheckout(input: {
  sessionId: string;
  idempotencyKey: string;
  productIds: string[];
  recipient: Recipient;
  deliveryAddress: string;
  deliveryDate?: string;
  giftMessage?: string;
}): Promise<CheckoutResult> {
  const response = await fetch(`${API_URL}/checkout`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      session_id: input.sessionId,
      idempotency_key: input.idempotencyKey,
      product_ids: input.productIds,
      recipient: input.recipient,
      delivery_address: input.deliveryAddress,
      delivery_date: input.deliveryDate,
      gift_message: input.giftMessage,
    }),
  });
  return parse<CheckoutResult>(response);
}

export async function requestDeliveryQuote(input: {
  sessionId: string;
  productIds: string[];
  location: string;
  requestedDate: string;
}): Promise<DeliveryQuote> {
  const response = await fetch(`${API_URL}/delivery/quote`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      session_id: input.sessionId,
      product_ids: input.productIds,
      location: input.location,
      requested_date: input.requestedDate,
    }),
  });
  return parse<DeliveryQuote>(response);
}

export async function getSessionHistory(sessionId: string): Promise<SessionHistory> {
  const response = await fetch(
    `${API_URL}/sessions/${encodeURIComponent(sessionId)}/messages`,
  );
  if (response.status === 404) {
    return { session_id: sessionId, messages: [] };
  }
  return parse<SessionHistory>(response);
}

export async function updateProductSelection(input: {
  sessionId: string;
  product: Product;
  selected: boolean;
}): Promise<{
  session_id: string;
  selected_product_ids: string[];
  cart_items: Product[];
  quantities: Record<string, number>;
  total: number;
}> {
  const response = await fetch(
    `${API_URL}/sessions/${encodeURIComponent(input.sessionId)}/selection`,
    {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        product_id: input.product.id,
        selected: input.selected,
        product: input.product,
      }),
    },
  );
  return parse(response);
}

export async function getSessionCart(sessionId: string): Promise<CartResponse> {
  const response = await fetch(
    `${API_URL}/sessions/${encodeURIComponent(sessionId)}/cart`,
  );
  if (response.status === 404) {
    return { session_id: sessionId, items: [], quantities: {}, total: 0 };
  }
  return parse<CartResponse>(response);
}

export async function updateCartQuantity(input: {
  sessionId: string;
  productId: string;
  quantity: number;
}): Promise<CartResponse> {
  const response = await fetch(
    `${API_URL}/sessions/${encodeURIComponent(input.sessionId)}/cart/${encodeURIComponent(input.productId)}`,
    {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ quantity: input.quantity }),
    },
  );
  return parse<CartResponse>(response);
}
