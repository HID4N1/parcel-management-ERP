import { apiRequest } from "@/lib/api-client";

export type PricingConfiguration = {
  pickup_rate: string; home_delivery_rate: string; weight_tolerance: string;
  minimum_billable_weight: string; minimum_standard_price: string; minimum_forfait_price: string;
  revision: number; updated_at: string | null; updated_by: { id: number; name: string } | null;
};
export type PricingValues = Pick<PricingConfiguration, "pickup_rate" | "home_delivery_rate" | "weight_tolerance" | "minimum_billable_weight" | "minimum_standard_price" | "minimum_forfait_price">;
export type PreviewInput = {
  pricing_type: "STANDARD" | "FORFAIT"; delivery_mode: "PICKUP" | "HOME_DELIVERY";
  actual_weight?: string; manual_amount?: string; draft_configuration?: PricingValues;
};
export type Preview = {
  pricing_type: PreviewInput["pricing_type"]; delivery_mode: PreviewInput["delivery_mode"];
  actual_weight: string | null; rounded_weight: string | null; billable_weight: string | null;
  applied_rate: string | null; applied_minimum: string; minimum_applied: boolean;
  final_amount: string; currency: "MAD"; configuration_revision: number; draft_applied: boolean;
};
export const pricingService = {
  get: () => apiRequest<PricingConfiguration>("/pricing/configuration/"),
  update: (values: PricingValues, revision: number) => apiRequest<PricingConfiguration>("/pricing/configuration/", { method: "PUT", body: { ...values, revision } }),
  preview: (input: PreviewInput, signal?: AbortSignal) => apiRequest<Preview>("/pricing/preview/", { method: "POST", body: input, signal }),
};
