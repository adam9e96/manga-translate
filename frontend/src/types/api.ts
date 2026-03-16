export interface BoundingBox {
  x: number;
  y: number;
  width: number;
  height: number;
}

export interface PageSummary {
  index: number;
  name: string;
  width: number;
  height: number;
  image_url: string;
}

export interface DocumentOpenResponse {
  document_id: string;
  file_name: string;
  media_type: string;
  pages: PageSummary[];
}

export interface TranslationRegion {
  text: string;
  translated_text: string;
  source_language: string;
  confidence: number;
  box: BoundingBox;
}

export interface TranslationResponse {
  document_id: string;
  page_index: number;
  target_language: string;
  regions: TranslationRegion[];
  translated_image_url: string | null;
}
