import styles from './sentimentRadio.module.css'
import type { Sentiment } from '../../../../store/slices/interactionFormSlice'

export function SentimentRadio({
  value,
  onChange,
}: {
  value: Sentiment
  onChange: (v: Sentiment) => void
}) {
  return (
    <div className={styles.group} role="radiogroup" aria-label="HCP sentiment">
      <button
        type="button"
        className={value === 'positive' ? styles.active : styles.option}
        onClick={() => onChange('positive')}
      >
        <span className={styles.icon}>😊</span>
        Positive
      </button>
      <button
        type="button"
        className={value === 'neutral' ? styles.active : styles.option}
        onClick={() => onChange('neutral')}
      >
        <span className={styles.icon}>😐</span>
        Neutral
      </button>
      <button
        type="button"
        className={value === 'negative' ? styles.active : styles.option}
        onClick={() => onChange('negative')}
      >
        <span className={styles.icon}>🙁</span>
        Negative
      </button>
    </div>
  )
}

