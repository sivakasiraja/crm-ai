import styles from './chatBubble.module.css'
import type { ChatMessage } from '../../../../store/slices/chatSlice'

export function ChatBubble({ msg }: { msg: ChatMessage }) {
  const isUser = msg.role === 'user'
  const isSuccess = msg.variant === 'aiSuccess'

  return (
    <div className={isUser ? styles.rowUser : styles.rowAi}>
      <div
        className={
          isUser
            ? styles.bubbleUser
            : isSuccess
              ? styles.bubbleAiSuccess
              : styles.bubbleAi
        }
      >
        {msg.text}
      </div>
    </div>
  )
}

