import { useMemo, useState } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import { ChatBubble } from './components/ChatBubble'
import { SentimentRadio } from './components/SentimentRadio'
import { Chip } from './components/Chip'
import styles from './logHcpInteractionScreen.module.css'
import type { RootState } from '../../store/store'
import {
  appendFollowupAction,
  mockPatchInteraction,
  removeMaterial,
  removeSample,
  setAttendees,
  setDate,
  setFollowupActions,
  setHcpName,
  setInteractionType,
  setOutcomes,
  setSentiment,
  setTopicsDiscussed,
  setTime,
} from '../../store/slices/interactionFormSlice'
import { addMessage } from '../../store/slices/chatSlice'
import { postChat } from '../../store/thunks/chatThunks'

const interactionTypes = ['Meeting', 'Call', 'Email', 'Conference'] as const

export function LogHcpInteractionScreen() {
  const dispatch = useDispatch()
  const form = useSelector((s: RootState) => s.interactionForm)
  const chat = useSelector((s: any) => s.chatSlice.messages)

  const [chatInput, setChatInput] = useState('')

  const aiSuggestedFollowups = useMemo(() => {
    const list = (form as any).suggestedFollowups
    if (Array.isArray(list)) return list as string[]

    // backward compat (if state still had snake_case)
    const listSnake = (form as any).suggested_followups
    if (Array.isArray(listSnake)) return listSnake as string[]

    return [] as string[]
  }, [form])


  function onChipClick(text: string) {
    dispatch(appendFollowupAction(text))
  }

  function onLog() {
    const userText = chatInput.trim()
    if (!userText) return

    dispatch(
      addMessage({
        role: 'user',
        text: userText,
        timestamp: Date.now(),
      }),
    )

    dispatch(postChat({ message: userText }) as any)
      .unwrap()
      .then((res: any) => {
        const materialsShared = res?.form?.materials_shared as string[] | string | null
        const samplesDistributed = res?.form?.samples_distributed as string[] | string | null


        const normalizeStringList = (v: any): string[] => {
          if (!v) return []
          if (Array.isArray(v)) {
            return v.map((x) => String(x).trim()).filter(Boolean)
          }
          if (typeof v === 'string') {
            const s = v.trim()
            if (!s) return []

            // If backend returns "['a', 'b']" as a string, try to parse it.
            try {
              if (s.startsWith('[') && s.endsWith(']')) {
                const parsed = JSON.parse(s.replace(/'/g, '"'))
                if (Array.isArray(parsed)) return parsed.map((x) => String(x).trim()).filter(Boolean)
              }
            } catch {}

            // Fallback: treat as comma-separated list.
            return s.split(',').map((x) => x.trim()).filter(Boolean)
          }
          return []
        }

        const suggestedFollowups = normalizeStringList(
          (res?.form?.suggested_followups || res?.form?.suggestedFollowups || []) as any,
        ) as string[]

        const aiSuggestedFollowupsFromResponse = suggestedFollowups

        // kept for backward-compat; UI uses mocked interactionForm state for followups


        const materialsArr = normalizeStringList(materialsShared)
        const samplesArr = normalizeStringList(samplesDistributed)

        dispatch(
          mockPatchInteraction({
            ...res.form,
            materialsShared: materialsArr,
            samplesDistributed: samplesArr,
          } as any),
        )


        dispatch(
          addMessage({
            role: 'ai',
            variant: 'aiSuccess',
            text:
              (res.chat as string) ||
              'Logged interaction details — form updated from your chat. You can still edit anything before saving.',
            timestamp: Date.now() + 1,
          }),
        )
      })
      .catch((err: any) => {
        dispatch(
          addMessage({
            role: 'ai',
            variant: 'aiInfo',
            text: String(err?.message || err || 'Chat request failed'),
            timestamp: Date.now() + 1,
          }),
        )
      })
      .finally(() => setChatInput(''))
  }

  return (
    <div className={styles.page}>
      <div className={styles.grid}>
        <div className={styles.card}>
          <div className={styles.cardTitle}>Interaction Details</div>

          {/* Row 1 */}
          <div className={styles.rowTwo}>
            <div className={styles.field}>
              <label className={styles.label}>HCP Name</label>
              <input
                className={styles.input}
                placeholder="Search or select HCP..."
                value={form.hcpName ?? ""}

                onChange={(e) => dispatch(setHcpName(e.target.value))}
              />
            </div>

            <div className={styles.field}>
              <label className={styles.label}>Interaction Type</label>
              <select
                className={styles.select}
                value={form.interactionType}
                onChange={(e) => dispatch(setInteractionType(e.target.value as any))}
              >
                {interactionTypes.map((t) => (
                  <option key={t} value={t}>
                    {t}
                  </option>
                ))}
              </select>
            </div>
          </div>

          {/* Row 2 */}
          <div className={styles.rowTwo}>
            <div className={styles.field}>
              <label className={styles.label}>Date</label>
              <input
                className={styles.input}
                type="date"
                value={form.date ?? ""}
                onChange={(e) => dispatch(setDate(e.target.value))}
              />
            </div>
            <div className={styles.field}>
              <label className={styles.label}>Time</label>
              <input
                className={styles.input}
                type="time"
                value={form.time ?? ""}
                onChange={(e) => dispatch(setTime(e.target.value))}
              />
            </div>

          </div>

          <div className={styles.field}>
            <label className={styles.label}>Attendees</label>
              <input
                className={styles.input}
                placeholder="Enter names or search..."
                value={form.attendees ?? ""}
                onChange={(e) => dispatch(setAttendees(e.target.value))}
              />

          </div>

          <div className={styles.field}>
            <label className={styles.label}>Topics Discussed</label>
            <textarea
              className={styles.textarea}
              placeholder="Discussed topics..."
              value={form.topicsDiscussed ?? ""}
              onChange={(e) => dispatch(setTopicsDiscussed(e.target.value))}
            />

            <div className={styles.subLinkRow}>
              <a href="#" onClick={(e) => e.preventDefault()}>
                Summarize from Voice Note (Requires Consent)
              </a>
            </div>
          </div>

          <div className={styles.sectionTitle}>Materials Shared / Samples Distributed</div>

          <div className={styles.splitSection}>
            <div className={styles.field}>
              <div className={styles.sectionHeaderRow}>
                <label className={styles.labelStrong}>Materials Shared</label>
                <button
                  type="button"
                  className={styles.secondaryBtn}
                  onClick={() => {}}
                >
                  Search/Add
                </button>
              </div>

              {form.materialsShared.length === 0 ? (
                <div className={styles.placeholder}>No materials added.</div>
              ) : (
                <div className={styles.list}>
                  {form.materialsShared.map((m, idx) => (
                    <div key={`${m}-${idx}`} className={styles.listItem}>
                      <span>{m}</span>
                      <button
                        type="button"
                        className={styles.removeBtn}
                        onClick={() => dispatch(removeMaterial(idx))}
                      >
                        ✕
                      </button>
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div className={styles.field}>
              <div className={styles.sectionHeaderRow}>
                <label className={styles.labelStrong}>Samples Distributed</label>
                <button
                  type="button"
                  className={styles.secondaryBtn}
                  onClick={() => {}}
                >
                  Add Sample
                </button>
              </div>

              {form.samplesDistributed.length === 0 ? (
                <div className={styles.placeholder}>No samples added.</div>
              ) : (
                <div className={styles.list}>
                  {form.samplesDistributed.map((s, idx) => (
                    <div key={`${s}-${idx}`} className={styles.listItem}>
                      <span>{s}</span>
                      <button
                        type="button"
                        className={styles.removeBtn}
                        onClick={() => dispatch(removeSample(idx))}
                      >
                        ✕
                      </button>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>

          <div className={styles.field}>
            <label className={styles.labelStrong}>Observed/Inferred HCP Sentiment</label>
            <SentimentRadio value={form.sentiment} onChange={(v) => dispatch(setSentiment(v))} />
          </div>

          <div className={styles.field}>
            <label className={styles.label}>Outcomes</label>
            <textarea
              className={styles.textarea}
              placeholder="Outcome summary..."
              value={form.outcomes ?? ""}
              onChange={(e) => dispatch(setOutcomes(e.target.value))}
            />
          </div>

          <div className={styles.field}>
            <label className={styles.label}>Follow-up Actions</label>
            <textarea
              className={styles.textarea}
              placeholder="Actions to take next..."
              value={form.followupActions ?? ""}
              onChange={(e) => dispatch(setFollowupActions(e.target.value))}
            />
          </div>


          <div className={styles.field}>
            <label className={styles.labelStrong}>AI Suggested Follow-ups</label>
            <div className={styles.chipsRow}>
              {aiSuggestedFollowups.map((c) => (
                <Chip key={c} text={c} onClick={() => onChipClick(c)} />
              ))}
            </div>
          </div>
        </div>

        <div className={styles.card}>
          <div className={styles.aiHeaderRow}>
            <div className={styles.aiHeaderLeft}>
              <div className={styles.robotIcon}>🤖</div>
              <div>
                <div className={styles.aiTitle}>AI Assistant</div>
                <div className={styles.aiSub}>Log interaction details here via chat</div>
              </div>
            </div>
          </div>

          <div className={styles.chatHistory}>
            {(chat as any).map((msg: any) => (
              <ChatBubble key={msg.timestamp} msg={msg} />
            ))}
          </div>

          <div className={styles.chatComposer}>
            <input
              className={styles.chatInput}
              placeholder="Describe interaction..."
              value={chatInput ?? ''}

              onChange={(e) => setChatInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter') onLog()
              }}
            />
            <button type="button" className={styles.primaryBtn} onClick={onLog}>
              Log
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}

