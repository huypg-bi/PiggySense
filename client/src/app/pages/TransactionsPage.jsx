import TransactionHistory from '@/features/transactions/components/TransactionHistory'

export default function TransactionsPage() {
  // From lg up the panel is as tall as the screen minus the header (61px) and the page padding
  // (2 x 16px), so the page itself does not scroll.
  return <TransactionHistory className="lg:h-[calc(100dvh-93px)] lg:max-h-[52rem] lg:min-h-[32rem]" />
}
