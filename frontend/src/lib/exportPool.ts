export type ExportPoolItem = {
  listingProductId: number;
  rawProductId: number;
  mode: "fine_operation" | "light_mutation";
  titleCn?: string | null;
  titleEn?: string | null;
  categoryId?: string | null;
  createdAt: string;
};

const storageKey = "listing-studio-export-pool:v1";

function safeParse<T>(value: string | null): T | null {
  if (!value) return null;
  try {
    return JSON.parse(value) as T;
  } catch {
    return null;
  }
}

export function listExportPool(): ExportPoolItem[] {
  if (typeof window === "undefined") return [];
  const parsed = safeParse<ExportPoolItem[]>(window.localStorage.getItem(storageKey));
  return Array.isArray(parsed) ? parsed : [];
}

export function upsertExportPool(item: ExportPoolItem): void {
  if (typeof window === "undefined") return;
  const current = listExportPool();
  const next = [item, ...current.filter((row) => row.listingProductId !== item.listingProductId)];
  window.localStorage.setItem(storageKey, JSON.stringify(next));
}

export function removeFromExportPool(listingProductId: number): void {
  if (typeof window === "undefined") return;
  const next = listExportPool().filter((row) => row.listingProductId !== listingProductId);
  window.localStorage.setItem(storageKey, JSON.stringify(next));
}

