import { createSlice, PayloadAction } from '@reduxjs/toolkit'

export type Sentiment = 'positive' | 'neutral' | 'negative'

export type InteractionFormState = {
  activeInteractionId: number | null
  hcpName: string
  interactionType: 'Meeting' | 'Call' | 'Email' | 'Conference'
  date: string
  time: string
  attendees: string
  topicsDiscussed: string

  materialsShared: string[]
  samplesDistributed: string[]

  sentiment: Sentiment
  outcomes: string
  followupActions: string
  suggestedFollowups: string[]
}

// Note: backend payload uses snake_case `suggested_followups`.
// We keep only camelCase in state to match UI typing.
const initialState: InteractionFormState = {

  activeInteractionId: null,
  hcpName: '',
  interactionType: 'Meeting',
  date: '',
  time: '',
  attendees: '',
  topicsDiscussed: '',

  materialsShared: [],
  samplesDistributed: [],

  sentiment: 'neutral',
  outcomes: '',
  followupActions: '',
  suggestedFollowups: [],
}

const interactionFormSlice = createSlice({
  name: 'interactionForm',
  initialState,
  reducers: {
    setField: (
      state,
      action: PayloadAction<{ key: keyof InteractionFormState; value: InteractionFormState[keyof InteractionFormState] }>,
    ) => {
      state[action.payload.key] = action.payload.value as never
    },

    setHcpName: (state, action: PayloadAction<string>) => {
      state.hcpName = action.payload
    },
    setInteractionType: (
      state,
      action: PayloadAction<InteractionFormState['interactionType']>,
    ) => {
      state.interactionType = action.payload
    },

    setDate: (state, action: PayloadAction<string>) => {
      state.date = action.payload
    },
    setTime: (state, action: PayloadAction<string>) => {
      state.time = action.payload
    },
    setAttendees: (state, action: PayloadAction<string>) => {
      state.attendees = action.payload
    },
    setTopicsDiscussed: (state, action: PayloadAction<string>) => {
      state.topicsDiscussed = action.payload
    },

    addMaterial: (state, action: PayloadAction<string>) => {
      const v = action.payload.trim()
      if (!v) return
      state.materialsShared.push(v)
    },
    removeMaterial: (state, action: PayloadAction<number>) => {
      state.materialsShared.splice(action.payload, 1)
    },

    addSample: (state, action: PayloadAction<string>) => {
      const v = action.payload.trim()
      if (!v) return
      state.samplesDistributed.push(v)
    },
    removeSample: (state, action: PayloadAction<number>) => {
      state.samplesDistributed.splice(action.payload, 1)
    },

    setSentiment: (state, action: PayloadAction<Sentiment>) => {
      state.sentiment = action.payload
    },

    setOutcomes: (state, action: PayloadAction<string>) => {
      state.outcomes = action.payload
    },
    setFollowupActions: (state, action: PayloadAction<string>) => {
      state.followupActions = action.payload
    },

    appendFollowupAction: (state, action: PayloadAction<string>) => {
      const text = action.payload.trim()
      if (!text) return
      const existing = state.followupActions.trim()
      state.followupActions = existing ? `${existing}\n${text}` : text
    },

    setActiveInteractionId: (state, action: PayloadAction<number | null>) => {
      state.activeInteractionId = action.payload
    },

    clearForm: (state) => {
      Object.assign(state, initialState)
    },

    mockPatchInteraction: (
      state,
      action: PayloadAction<Partial<InteractionFormState>>,
    ) => {
      Object.assign(state, action.payload)
    },
  },
})

export const {
  setField,
  setActiveInteractionId,
  clearForm,
  setHcpName,
  setInteractionType,
  setDate,
  setTime,
  setAttendees,
  setTopicsDiscussed,
  addMaterial,
  removeMaterial,
  addSample,
  removeSample,
  setSentiment,
  setOutcomes,
  setFollowupActions,
  appendFollowupAction,
  mockPatchInteraction,
} = interactionFormSlice.actions

export const interactionFormReducer = interactionFormSlice.reducer

