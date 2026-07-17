import { configureStore } from '@reduxjs/toolkit'
import { interactionFormReducer } from './slices/interactionFormSlice'
import { chatSliceReducer } from './slices/chatSlice'

export const store = configureStore({
  reducer: {
    interactionForm: interactionFormReducer,
    chatSlice: chatSliceReducer,
  },
})

export type RootState = ReturnType<typeof store.getState>
export type AppDispatch = typeof store.dispatch

