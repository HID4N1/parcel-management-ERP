import { parcelsService, type Parcel } from "@/services/parcels.service";

export async function issueAndPrint(parcel: Parcel, issued: (parcel: Parcel) => void): Promise<void> {
  const popup = window.open("", "_blank");
  if (!popup) throw new Error("Autorisez l’ouverture de la fenêtre d’impression, puis réessayez.");
  popup.opener = null;
  popup.document.title = "Préparation de l’étiquette";
  popup.document.body.textContent = "Enregistrement de l’émission de l’étiquette…";
  try {
    const result = await parcelsService.issue(parcel);
    issued(result.parcel);
    popup.location.replace(result.url);
  } catch (error) { popup.close(); throw error; }
}
