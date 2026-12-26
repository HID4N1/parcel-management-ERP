import { ApiError } from "@/lib/api-client";
import { errorMessage } from "@/components/parcels/shared";

export function paymentError(error: unknown) {
  if (error instanceof ApiError) {
    if (error.status === 404) return "Ce paiement ou cette page est introuvable ou n’est pas accessible.";
    if (error.status === 403) return "L’accès aux paiements est indisponible pour ce compte ou cette agence.";
  }
  return errorMessage(error);
}
