export type Language =
  | "auto"
  | "english"
  | "sinhala"
  | "tamil"
  | "singlish"
  | "thanglish";

export interface Recipient {
  relationship?: string | null;
  name?: string | null;
  phone?: string | null;
  location?: string | null;
  preferences: string[];
  quantity: number;
}

export interface Product {
  id: string;
  name: string;
  category: string;
  price: number;
  currency: string;
  image_url?: string | null;
  available: boolean;
  delivery_tags: string[];
  reason: string;
  confidence: number;
}

export interface Bundle {
  id: string;
  name: string;
  strategy: string;
  product_ids: string[];
  total: number;
  currency: string;
  savings: number;
  delivery_label: string;
  score: number;
}

export interface DeliveryQuote {
  available: boolean;
  location: string;
  estimated_date: string;
  cost: number;
  currency: string;
  confidence: number;
  message: string;
}

export interface CheckoutResult {
  checkout_id: string;
  payment_url: string;
  expires_at?: string | null;
  status: string;
}

export interface TrackingEvent {
  status: string;
  label: string;
  occurred_at?: string | null;
  completed: boolean;
}

export interface TrackingResult {
  order_id: string;
  status: string;
  eta?: string | null;
  location?: string | null;
  timeline: TrackingEvent[];
}

export interface AgentEvent {
  agent: string;
  label: string;
  status: "running" | "completed" | "skipped" | "degraded";
  detail: string;
  duration_ms: number;
  tool?: string | null;
  timestamp: string;
}

export interface ShoppingContext {
  session_id: string;
  language: Language;
  normalized_message: string;
  customer_type: string;
  intent: string;
  recipient: Recipient;
  occasion?: string | null;
  cultural_context?: string | null;
  budget?: number | null;
  delivery_location?: string | null;
  delivery_date?: string | null;
  strategy: string;
  selected_product_ids: string[];
  cart_items: Product[];
  cart_quantities: Record<string, number>;
}

export interface ChatResponse {
  conversation_id: string;
  response: string;
  context: ShoppingContext;
  recommendations: Product[];
  bundles: Bundle[];
  delivery_quote?: DeliveryQuote | null;
  checkout?: CheckoutResult | null;
  tracking?: TrackingResult | null;
  agent_events: AgentEvent[];
  correlation_id: string;
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
}

export interface SessionHistory {
  session_id: string;
  messages: Array<Pick<ChatMessage, "role" | "content">>;
}

export interface CartResponse {
  session_id: string;
  items: Product[];
  quantities: Record<string, number>;
  total: number;
}
