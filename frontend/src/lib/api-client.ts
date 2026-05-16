import { WpCurvePoint } from "@/lib/types";

export async function fetchGameCurve(gameId: string): Promise<WpCurvePoint[]> {
  const res = await fetch(`/data/game/${gameId}.json`);
  if (!res.ok) throw new Error(`game ${gameId} not found`);
  return res.json();
}
