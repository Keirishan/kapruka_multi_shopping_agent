import { redirect } from "next/navigation";

export default function RecipientsPage() {
  redirect("/concierge?prompt=Help%20me%20shop%20for%20someone");
}
