import { createSlice, PayloadAction } from '@reduxjs/toolkit'

export type ChatMessage = {
  role: 'user' | 'ai' | 'system'
  text: string
  timestamp: number
  variant?: 'aiSuccess' | 'aiInfo'
}

type ChatState = {
  messages: ChatMessage[]
}

const initialState: ChatState = {
  messages: [
    {
      role: 'ai',
      text: 'Hi — describe your interaction in chat and I will auto-fill the form for you.',
      timestamp: Date.now(),
      variant: 'aiInfo',
    },
  ],
}

const chatSlice = createSlice({
  name: 'chatSlice',
  initialState,
  reducers: {
    addMessage: (state, action: PayloadAction<ChatMessage>) => {
      state.messages.push(action.payload)
    },
    clearChat: (state) => {
      state.messages = initialState.messages
    },
  },
})

export const { addMessage, clearChat } = chatSlice.actions
export const chatSliceReducer = chatSlice.reducer

