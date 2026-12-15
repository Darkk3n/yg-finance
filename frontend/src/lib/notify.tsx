// Toasts (UI_DESIGN §5): our own markup through Sonner's headless `toast.custom`, so Sonner only
// handles position, stacking and swipe. Call `notify.success(...)` / `notify.error(...)`.
import { CircleAlert, CircleCheck } from 'lucide-react'
import { toast } from 'sonner'

import { es } from '../i18n/es'

type Kind = 'success' | 'error'

const ToastCard = ({ id, kind, message }: { id: string | number; kind: Kind; message: string }) => {
  const Icon = kind === 'success' ? CircleCheck : CircleAlert
  return (
    // Errors interrupt (`alert`), successes wait their turn (`status`), as §8 asks.
    <div role={kind === 'error' ? 'alert' : 'status'} className="w-full">
      <button
        type="button"
        aria-label={`${message}. ${es.common.dismiss}`}
        onClick={() => toast.dismiss(id)}
        className="mx-auto flex w-full max-w-[360px] items-center gap-3 rounded-card bg-surface px-4 py-3 text-left text-body text-ink shadow-float dark:bg-surface-2"
      >
        <Icon
          size={20}
          strokeWidth={1.8}
          aria-hidden="true"
          className={kind === 'success' ? 'shrink-0 text-income' : 'shrink-0 text-negative'}
        />
        <span>{message}</span>
      </button>
    </div>
  )
}

function show(kind: Kind, message: string, duration: number) {
  toast.custom((id) => <ToastCard id={id} kind={kind} message={message} />, { duration })
}

export const notify = {
  success: (message: string) => show('success', message, 3000),
  error: (message: string) => show('error', message, 5000),
}
