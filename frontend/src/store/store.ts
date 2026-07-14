import { configureStore } from '@reduxjs/toolkit'
import hcpReducer from './hcpSlice'
import interactionReducer from './interactionSlice'
import chatReducer from './chatSlice'
import formReducer from './formSlice'

export const store = configureStore({
  reducer: {
    hcp: hcpReducer,
    interactions: interactionReducer,
    chat: chatReducer,
    form: formReducer,
  },
})

export type RootState = ReturnType<typeof store.getState>
export type AppDispatch = typeof store.dispatch
