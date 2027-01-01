import type { OrganizeOverview } from "@/types/organize"

/** Transações sem categoria, somando todos os grupos. */
export function countUncategorized(organize: OrganizeOverview): number {
  return organize.groups.reduce((total, group) => total + group.count, 0)
}
