import Link from "next/link";

export default function Home() {
  return (
    <main style={{ fontFamily: "sans-serif", maxWidth: 640, margin: "2rem auto", padding: "0 1rem" }}>
      <h1>SupportDesk AI</h1>
      <p>
        <Link href="/businesses">Businesses</Link>
      </p>
    </main>
  );
}
