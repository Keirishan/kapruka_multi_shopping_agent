import { redirect } from "next/navigation";

export default function GiftFinderPage() {
  redirect("/concierge?prompt=Show%20me%20gift%20ideas");
}
