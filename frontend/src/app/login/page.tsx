export default function LoginPage() {
  return (
    <main className="login-page">
      <div className="login-panel">
        <p className="login-brand">Gestion des colis</p>
        <h1>Connexion</h1>
        <p className="login-description">Accédez à votre espace de travail.</p>
        <form className="login-form">
          <label htmlFor="email">Adresse e-mail</label>
          <input id="email" name="email" type="email" autoComplete="email" />
          <label htmlFor="password">Mot de passe</label>
          <input id="password" name="password" type="password" autoComplete="current-password" />
          <button type="submit" disabled>Se connecter</button>
        </form>
      </div>
    </main>
  );
}
