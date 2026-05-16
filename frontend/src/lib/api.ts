/**
 * Server-side static-data loader. Reads precomputed JSON from `public/data/`.
 * Importing this from a client component will fail the build (fs is server-only).
 * For client-side fetches, use `@/lib/api-client`.
 */
import "server-only";

import { promises as fs } from "fs";
import path from "path";

import { CoachRow, Meta, PlayRow } from "@/lib/types";

const PUBLIC_DATA = path.join(process.cwd(), "public", "data");

async function readJson<T>(rel: string): Promise<T> {
  const fp = path.join(PUBLIC_DATA, rel);
  const raw = await fs.readFile(fp, "utf-8");
  return JSON.parse(raw) as T;
}

export async function loadMeta(): Promise<Meta> {
  return readJson<Meta>("meta.json");
}

export async function loadLeaderboard(season: number | null): Promise<CoachRow[]> {
  const file = season === null ? "coaches/all.json" : `coaches/${season}.json`;
  return readJson<CoachRow[]>(file);
}

export interface CoachIndexEntry {
  coach: string;
  slug: string;
  plays: number;
}

export async function loadCoachIndex(): Promise<CoachIndexEntry[]> {
  return readJson<CoachIndexEntry[]>("coaches/index.json");
}

export interface CoachPlays {
  coach: string;
  slug: string;
  plays: PlayRow[];
}

export async function loadCoachPlays(slug: string): Promise<CoachPlays | null> {
  try {
    return await readJson<CoachPlays>(`plays/${slug}.json`);
  } catch {
    return null;
  }
}
