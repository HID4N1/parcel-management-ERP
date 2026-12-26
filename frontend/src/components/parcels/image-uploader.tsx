/* eslint-disable @next/next/no-img-element -- Private authenticated images must bypass the public image optimizer. */
"use client";

import { Popup } from "@/components/ui/popup";
import { useEffect, useRef, useState } from "react";
import { apiUpload } from "@/lib/api-client";
import { createClientId } from "@/lib/client-id";
import { parcelsService, type ParcelImage, type ParcelOptions } from "@/services/parcels.service";
import { errorMessage } from "./shared";
import styles from "@/components/management/management.module.css";
import local from "./parcels.module.css";

type Upload = { key: string; file: File; url: string; progress: number; status: "pending" | "error" | "done"; error?: string; image?: ParcelImage };
export function ImageUploader({ images, onChange, options, onBusy, minimum = 0 }: { minimum?: number; images: ParcelImage[]; onChange: (images: ParcelImage[]) => void; options: ParcelOptions; onBusy: (busy: boolean) => void }) {
  const [uploads, setUploads] = useState<Upload[]>([]), [error, setError] = useState("");
  const currentImages = useRef(images), urls = useRef<string[]>([]);
  currentImages.current = images;
  useEffect(() => () => { urls.current.forEach(url => URL.revokeObjectURL(url)); }, []);
  useEffect(() => { onBusy(uploads.some(item => item.status !== "done")); }, [uploads, onBusy]);
  async function upload(item: Upload) {
    setUploads(items => items.map(value => value.key === item.key ? { ...value, status: "pending", error: "" } : value));
    try {
      const image = await apiUpload<ParcelImage>("/parcels/images/", item.file, progress => setUploads(items => items.map(value => value.key === item.key ? { ...value, progress } : value)));
      currentImages.current = [...currentImages.current, image]; onChange(currentImages.current);
      setUploads(items => items.filter(value => value.key !== item.key));
      URL.revokeObjectURL(item.url);
    } catch (error) { setUploads(items => items.map(value => value.key === item.key ? { ...value, status: "error", error: errorMessage(error) } : value)); }
  }
  function add(files: FileList | null) {
    if (!files) return;
    setError("");
    if (images.length + uploads.length + files.length > options.image_max_count) { setError(`Maximum ${options.image_max_count} images.`); return; }
    const added: Upload[] = [];
    for (const file of files) {
      if (file.size > options.image_max_bytes || !['image/jpeg', 'image/png', 'image/webp'].includes(file.type)) { setError(`Utilisez JPEG, PNG ou WebP, maximum ${Math.floor(options.image_max_bytes / 1048576)} Mo par image.`); continue; }
      let key: string;
      try { key = createClientId(); }
      catch (error) { setError(error instanceof Error ? error.message : "Impossible de préparer le dépôt."); break; }
      const url = URL.createObjectURL(file); urls.current.push(url);
      added.push({ key, file, url, progress: 0, status: "pending" });
    }
    setUploads(items => [...items, ...added]); added.forEach(item => void upload(item));
  }
  async function remove(image: ParcelImage) {
    setError("");
    try {
      // Attached evidence is archived by the parcel update, never deleted here.
      if (!('attached' in image)) await parcelsService.removeUpload(image.id);
      currentImages.current = currentImages.current.filter(value => value.id !== image.id); onChange(currentImages.current);
    } catch (error) { setError(errorMessage(error)); }
  }
  return <section className={local.stack}><h3>Photos du colis</h3><p className={local.pricingState}>Au moins une photo est obligatoire. JPEG, PNG ou WebP · maximum {options.image_max_count} photos de {Math.floor(options.image_max_bytes / 1048576)} Mo.</p>
    {images.length + uploads.length < options.image_max_count && <label className={local.dropzone}><span>Ajouter des photos</span><input type="file" accept="image/jpeg,image/png,image/webp" multiple onChange={event => { add(event.target.files); event.target.value = ""; }} /><small>Appareil photo ou galerie sur téléphone. Sur ordinateur, vous pouvez aussi déposer les fichiers ici.</small></label>}
    <div className={local.images}>{images.map((image, index) => <figure className={local.image} key={image.id}><img src={image.url} alt={`Photo du colis ${index + 1}`} /><button type="button" disabled={images.length <= minimum} title={images.length <= minimum ? "Conservez au moins une photo active." : undefined} onClick={() => void remove(image)}>Retirer la photo {index + 1}</button></figure>)}{uploads.map(item => <figure className={local.image} key={item.key}><img src={item.url} alt={`Aperçu de ${item.file.name}`} /><figcaption>{item.file.name}</figcaption><progress value={item.progress} max={100} aria-label={`Dépôt de ${item.file.name}`} />{item.status === "pending" ? <p role="status">{item.progress}% · {item.progress === 100 ? "Validation…" : "Dépôt…"}</p> : <><p role="alert" className={styles.error}>{item.error}</p><button type="button" onClick={() => void upload(item)}>Réessayer</button><button type="button" onClick={() => { setUploads(items => items.filter(value => value.key !== item.key)); URL.revokeObjectURL(item.url); }}>Retirer ce dépôt</button></>}</figure>)}</div>
    {error && <Popup tone="error" onClose={() => setError("")}>{error}</Popup>}
  </section>;
}
