import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api, newKey } from "./client";
import type { AttributeDetail, AttributeSummary, Block, Catalogue, Goal, Insight, LogEntry, Me, Plan, ProgressResult, Quest, Skill, Status } from "./types";

export const keys = {
  me: ["me"], status: ["status"], plan: ["plan"], attributes: ["attributes"], attribute: (k: string) => ["attribute", k],
  skill: (id: string) => ["skill", id], goals: ["goals"], quests: (f: string) => ["quests", f], insights: ["insights"],
  log: ["log"], history: ["history"], achievements: ["achievements"], reflection: (d: string) => ["reflection", d],
  capacity: ["capacity"], blocks: ["blocks"], northStar: ["northStar"], devices: ["devices"], catalogue: ["catalogue"],
};

export const useMe = () => useQuery({ queryKey: keys.me, queryFn: () => api<Me>("/me") });
export const useStatus = () => useQuery({ queryKey: keys.status, queryFn: () => api<Status>("/status") });
export const usePlan = () => useQuery({ queryKey: keys.plan, queryFn: () => api<Plan>("/plan/today") });
export const useAttributes = () => useQuery({ queryKey: keys.attributes, queryFn: () => api<AttributeSummary[]>("/attributes") });
export const useAttribute = (k: string) => useQuery({ queryKey: keys.attribute(k), queryFn: () => api<AttributeDetail>(`/attributes/${k}`) });
export const useSkill = (id: string | null) => useQuery({ queryKey: keys.skill(id ?? "-"), queryFn: () => api<Skill>(`/skills/${id}`), enabled: !!id });
export const useGoals = () => useQuery({ queryKey: keys.goals, queryFn: () => api<Goal[]>("/goals") });
export const useQuests = (filter: string) => useQuery({ queryKey: keys.quests(filter), queryFn: () => api<Quest[]>(`/quests?${filter}`) });
export const useInsights = () => useQuery({ queryKey: keys.insights, queryFn: () => api<Insight[]>("/insights") });
export const useLog = () => useQuery({ queryKey: keys.log, queryFn: () => api<LogEntry[]>("/system-log?limit=100") });
export const useCatalogue = () => useQuery({ queryKey: keys.catalogue, queryFn: () => api<Catalogue>("/onboarding/catalogue"), staleTime: Infinity });
export const useCapacity = () => useQuery({ queryKey: keys.capacity, queryFn: () => api<Record<string, string | number>>("/capacity") });
export const useBlocks = () => useQuery({ queryKey: keys.blocks, queryFn: () => api<Block[]>("/protected-blocks") });
export const useAchievements = () => useQuery({ queryKey: keys.achievements, queryFn: () => api<{ code: string; title: string; description: string; attribute: string | null; unlocked_at: string | null }[]>("/achievements") });

/** Invalidate everything a game action can change. */
export function useRefreshAll() {
  const qc = useQueryClient();
  return () => qc.invalidateQueries({ predicate: (q) => !["catalogue", "me"].includes(String(q.queryKey[0])) });
}

export function useQuestAction() {
  const refresh = useRefreshAll();
  return useMutation({
    mutationFn: ({ id, action, body }: { id: string; action: string; body?: unknown }) =>
      api<Quest>(`/quests/${id}/${action}`, { method: "POST", body, idempotencyKey: newKey() }),
    onSuccess: () => refresh(),
  });
}

export function useComplete() {
  const refresh = useRefreshAll();
  return useMutation({
    mutationFn: ({ id, body, key }: { id: string; body: unknown; key: string }) =>
      api<ProgressResult>(`/quests/${id}/complete`, { method: "POST", body, idempotencyKey: key }),
    onSuccess: () => refresh(),
  });
}
