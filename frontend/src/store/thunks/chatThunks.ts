import { createAsyncThunk } from "@reduxjs/toolkit";
import type { RootState, AppDispatch } from "../store";

export type ChatResponse = {
  chat: string;
  form: Record<string, any>;
};
const API = import.meta.env.VITE_API_URL || "http://localhost:8000";

console.log("========== CHAT CONFIG ==========");
console.log("VITE_API_URL =", import.meta.env.VITE_API_URL);
console.log("Resolved API =", API);
console.log("=================================");

export const postChat = createAsyncThunk<
  ChatResponse,
  { message: string; activeInteractionId?: number | null },
  { state: RootState; dispatch: AppDispatch }
>("chat/postChat", async ({ message }) => {
  const url = `${API}/api/chat`;

  console.group("CHAT REQUEST");
  console.log("API:", API);
  console.log("URL:", url);
  console.log("Message:", message);

  console.time("POST /api/chat");

  const res = await fetch(url, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ message }),
  });

  console.log("HTTP Status:", res.status);
  console.log("HTTP OK:", res.ok);
  console.timeEnd("POST /api/chat");

  if (!res.ok) {
    const text = await res.text().catch(() => "");
    console.error("CHAT REQUEST FAILED");
    console.error(text);
    throw new Error(text || `Chat request failed: ${res.status}`);
  }

  const json = (await res.json()) as ChatResponse;
  console.log("JSON:", json);
  console.groupEnd();

  return json;
});

