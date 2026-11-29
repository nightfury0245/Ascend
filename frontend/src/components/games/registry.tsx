import type { ComponentProps } from "react";
import { MultipleChoice } from "./MultipleChoice";

// Both template types share Gist's answer-card interaction; future engines require an explicit adapter.
export const GAME_TEMPLATES = { mcq_v1: MultipleChoice, true_false_v1: MultipleChoice };
export function GameQuestion({ template, ...props }: ComponentProps<typeof MultipleChoice> & { template: string }) {
  if (!Object.hasOwn(GAME_TEMPLATES, template)) return <p role="alert">This question format is not supported yet.</p>;
  const Renderer = GAME_TEMPLATES[template as keyof typeof GAME_TEMPLATES];
  return <Renderer {...props} />;
}
