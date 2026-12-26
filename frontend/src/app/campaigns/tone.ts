import type { Tone } from "@/components/ui";
import type { CampaignSummary } from "@/lib/api";

const TONES: Record<string, Tone> = {
  brief_review: "wait",
  plan_review: "wait",
  active: "good",
  cancelled: "plain",
};

export function campaignTone(campaign: CampaignSummary): Tone {
  return campaign.error_code ? "bad" : (TONES[campaign.status] ?? "info");
}
