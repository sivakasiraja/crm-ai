import styles from './chip.module.css'

export function Chip({ text, onClick }: { text: string; onClick: () => void }) {
  return (
    <button type="button" className={styles.chip} onClick={onClick}>
      + {text}
    </button>
  )
}

