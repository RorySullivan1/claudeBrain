import { BillingForm } from "./BillingForm";
import { OrdersList } from "./OrdersList";
import { ProfileForm } from "./ProfileForm";

export function SettingsPage({ me }: { me: { name: string; email: string; cardName: string; postcode: string } }) {
  return (
    <main>
      <h1>Account settings</h1>
      <ProfileForm initial={{ name: me.name, email: me.email }} />
      <BillingForm initial={{ cardName: me.cardName, postcode: me.postcode }} />
      <h2>Your orders</h2>
      <OrdersList />
    </main>
  );
}
