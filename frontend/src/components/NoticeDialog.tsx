import * as AlertDialog from '@radix-ui/react-alert-dialog'

import { es } from '../i18n/es'

interface NoticeDialogProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  title: string
  message: string
}

/** A blocked action (UI_DESIGN §5 "Dialog"): title, the reason, and only "Entendido". */
export const NoticeDialog = ({ open, onOpenChange, title, message }: NoticeDialogProps) => {
  return (
    <AlertDialog.Root open={open} onOpenChange={onOpenChange}>
      <AlertDialog.Portal>
        <AlertDialog.Overlay className="fixed inset-0 animate-fade-in bg-black/40" />
        <AlertDialog.Content className="fixed top-1/2 left-1/2 w-[300px] -translate-x-1/2 -translate-y-1/2 animate-dialog-in overflow-hidden rounded-card bg-surface text-center shadow-float motion-reduce:animate-fade-in dark:bg-surface-2">
          <div className="flex flex-col gap-1 px-4 pt-5 pb-4">
            <AlertDialog.Title className="text-title">{title}</AlertDialog.Title>
            <AlertDialog.Description className="text-table text-ink-muted">
              {message}
            </AlertDialog.Description>
          </div>
          <AlertDialog.Action className="flex min-h-11 w-full items-center justify-center border-t border-line text-title text-accent active:bg-surface-2">
            {es.common.understood}
          </AlertDialog.Action>
        </AlertDialog.Content>
      </AlertDialog.Portal>
    </AlertDialog.Root>
  )
}
