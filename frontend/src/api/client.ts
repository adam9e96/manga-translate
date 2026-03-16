import axios from "axios";
import type { DocumentOpenResponse, TranslationResponse } from "../types/api";

const api = axios.create({
  baseURL: "/api",
});

export async function uploadDocument(
  file: File,
): Promise<DocumentOpenResponse> {
  const form = new FormData();
  form.append("file", file);
  const { data } = await api.post<DocumentOpenResponse>("/documents", form);
  return data;
}

export function getPageImageUrl(
  documentId: string,
  pageIndex: number,
): string {
  return `/api/documents/${documentId}/pages/${pageIndex}/image`;
}

export async function translatePage(
  documentId: string,
  pageIndex: number,
  sourceLanguage = "auto",
  targetLanguage = "ko",
): Promise<TranslationResponse> {
  const { data } = await api.post<TranslationResponse>(
    `/documents/${documentId}/pages/${pageIndex}/translate`,
    null,
    { params: { source_language: sourceLanguage, target_language: targetLanguage } },
  );
  return data;
}
