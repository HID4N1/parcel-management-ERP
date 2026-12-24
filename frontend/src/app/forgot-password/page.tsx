import type { Metadata } from "next";
import { ForgotPasswordForm } from "./request-form";

export const metadata: Metadata = { title: "Mot de passe oublié | ColisDex" };
export default function ForgotPasswordPage() { return <ForgotPasswordForm />; }
