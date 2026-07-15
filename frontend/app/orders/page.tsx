import { redirect } from "next/navigation";

export default function OrdersPage() {
  redirect("/concierge?prompt=I%20want%20to%20track%20an%20order");
}
