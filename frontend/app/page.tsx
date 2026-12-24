"use client";

import { useCallback, useEffect, useState } from "react";
import Image from "next/image";
import { Activity, ArrowUpRight, Check, ExternalLink, Headphones, Library, Link2, LogOut, Music2, RefreshCw, ShieldCheck, UserRound, Users, type LucideIcon } from "lucide-react";

type Profile = {
  id: string;
  display_name?: string | null;
  email?: string;
  images?: { url: string }[];
  followers?: { total: number };
  external_urls?: { spotify: string };
  product?: string;
};
type Playlist = { id: string; name: string; description?: string; images?: { url: string }[]; tracks?: { total: number }; items?: { total: number }; owner?: { display_name?: string }; external_urls?: { spotify: string } };

const API_BASE_PATH = process.env.NEXT_PUBLIC_API_BASE_PATH || "/api";

function apiUrl(path: string): string {
  return `${API_BASE_PATH}${path.startsWith("/") ? path : `/${path}`}`;
}

async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(apiUrl(path), { ...init, credentials: "include", headers: { "Content-Type": "application/json", ...init?.headers } });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.detail || "Something went wrong. Please try again.");
  }
  if (response.status === 204) return undefined as T;
  return response.json();
}

function Stat({ icon: Icon, label, value }: { icon: LucideIcon; label: string; value: string }) {
  return <div className="panel rounded-2xl p-5"><div className="flex items-center gap-2 text-sm muted"><Icon size={16}/>{label}</div><div className="mt-3 text-3xl font-semibold tracking-tight">{value}</div></div>;
}

export default function Home() {
  const [profile, setProfile] = useState<Profile | null>(null);
  const [playlists, setPlaylists] = useState<Playlist[]>([]);
  const [totalPlaylists, setTotalPlaylists] = useState(0);
  const [hasMore, setHasMore] = useState(false);
  const [connected, setConnected] = useState(false);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [profileUrl, setProfileUrl] = useState("");
  const [validatedUrl, setValidatedUrl] = useState("");

  const loadDashboard = useCallback(async () => {
    setLoading(true); setError("");
    try {
      const status = await api<{ connected: boolean; profile: Profile | null }>("/auth/status");
      setConnected(status.connected);
      if (status.connected) {
        const [me, list] = await Promise.all([
          api<Profile>("/me"),
          api<{ items: Playlist[]; total: number }>("/playlists?limit=12&offset=0"),
        ]);
        setProfile(me); setPlaylists(list.items); setTotalPlaylists(list.total); setHasMore(list.total > list.items.length);
      } else { setProfile(null); setPlaylists([]); setTotalPlaylists(0); setHasMore(false); }
    } catch (e) { setError(e instanceof Error ? e.message : "Could not load your Spotify account."); }
    finally { setLoading(false); }
  }, []);

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const authError = params.get("auth_error");
    if (authError) setError(authError === "denied" ? "Spotify authorization was cancelled." : authError === "invalid_state" ? "The sign-in session expired. Please connect again." : "Spotify could not complete the connection. Please try again.");
    if (params.has("connected") || params.has("auth_error")) window.history.replaceState({}, "", window.location.pathname);
    void loadDashboard();
  }, [loadDashboard]);

  async function loadMorePlaylists() {
    if (!hasMore || busy) return;
    setBusy(true);
    try {
      const next = await api<{ items: Playlist[]; total: number }>("/playlists?limit=12&offset=" + playlists.length);
      setPlaylists(current => [...current, ...next.items]);
      setHasMore(next.total > playlists.length + next.items.length);
    } catch (e) { setError(e instanceof Error ? e.message : "Could not load more playlists."); }
    finally { setBusy(false); }
  }

  async function logout() {
    setBusy(true);
    try { await api("/auth/logout", { method: "POST" }); await loadDashboard(); }
    catch (e) { setError(e instanceof Error ? e.message : "Could not disconnect."); }
    finally { setBusy(false); }
  }

  async function validateProfile(e: React.FormEvent) {
    e.preventDefault(); setError("");
    try {
      const result = await api<{ url: string }>("/profile/validate", { method: "POST", body: JSON.stringify({ profile_url: profileUrl }) });
      setValidatedUrl(result.url);
    } catch (e) { setValidatedUrl(""); setError(e instanceof Error ? e.message : "Invalid Spotify profile link."); }
  }

  const avatar = profile?.images?.[0]?.url;
  const spotifyProfile = profile?.external_urls?.spotify;

  return (
    <main className="min-h-screen">
      <div className="mx-auto max-w-7xl px-5 py-6 sm:px-8 lg:px-10">
        <header className="flex items-center justify-between border-b border-white/10 pb-6">
          <a href="#" className="flex items-center gap-3">
            <span className="grid h-10 w-10 place-items-center rounded-xl bg-[#1ed760] text-[#061008]"><Headphones size={22}/></span>
            <span><span className="block text-sm font-semibold tracking-wide">SPOTIFY</span><span className="block text-xs muted">PROFILE ASSISTANT</span></span>
          </a>
          <div className="flex items-center gap-2 rounded-full border border-white/10 px-3 py-2 text-xs muted"><span className="h-2 w-2 rounded-full bg-[#1ed760]"/> WEB DASHBOARD <span className="hidden sm:inline">· 2026</span></div>
        </header>

        <section className="grid gap-8 py-10 lg:grid-cols-[1.15fr_.85fr] lg:items-end">
          <div>
            <div className="mb-4 inline-flex items-center gap-2 rounded-full border border-[#1ed760]/20 bg-[#1ed760]/5 px-3 py-1.5 text-xs text-[#76e99e]"><Activity size={14}/> YOUR MUSIC, AT A GLANCE</div>
            <h1 className="max-w-2xl text-4xl font-semibold leading-tight tracking-[-.04em] sm:text-5xl lg:text-6xl">Your Spotify world.<br/><span className="text-[#1ed760]">One dashboard.</span></h1>
            <p className="mt-5 max-w-xl text-base leading-7 muted">Connect your existing account to view your profile, follower count and playlists in one focused space.</p>
          </div>
          <div className="panel green-glow rounded-3xl p-6 sm:p-7">
            <div className="flex items-center justify-between"><div className="text-sm font-medium">Account connection</div><ShieldCheck className="text-[#1ed760]" size={19}/></div>
            {loading ? <div className="mt-7 animate-pulse text-sm muted">Checking connection…</div> : connected && profile ? (
              <div className="mt-6 flex items-center gap-4">
                <div className="relative h-14 w-14 overflow-hidden rounded-full bg-white/10">{avatar ? <Image src={avatar} alt="Spotify profile" fill unoptimized className="object-cover"/> : <UserRound className="m-4 muted"/>}</div>
                <div className="min-w-0 flex-1"><div className="truncate font-semibold">{profile.display_name || profile.id}</div><div className="mt-1 text-xs text-[#1ed760]">Connected · {profile.id}</div></div>
                <button onClick={logout} disabled={busy} title="Disconnect" className="rounded-xl border border-white/10 p-3 text-sm hover:bg-white/5 disabled:opacity-50"><LogOut size={17}/></button>
              </div>
            ) : (
              <><p className="mt-3 text-sm leading-6 muted">Authorize securely with Spotify. Your password is entered only on Spotify’s official website.</p><a href={apiUrl("/auth/login")} className="mt-6 flex w-full items-center justify-center gap-2 rounded-xl bg-[#1ed760] px-5 py-3.5 font-semibold text-[#071009] transition hover:bg-[#3be477]">Connect Spotify <ArrowUpRight size={17}/></a></>
            )}
            {connected && spotifyProfile && <a href={spotifyProfile} target="_blank" rel="noreferrer" className="mt-5 inline-flex items-center gap-2 text-sm text-[#8ee9aa] hover:text-white">Open Spotify profile <ExternalLink size={14}/></a>}
          </div>
        </section>

        {error && <div role="alert" className="mb-6 rounded-xl border border-red-400/20 bg-red-400/5 px-4 py-3 text-sm text-red-300">{error}</div>}

        {connected && profile ? <>
          <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <Stat icon={UserRound} label="Spotify account" value={profile.display_name || profile.id}/>
            <Stat icon={Users} label="Followers" value={(profile.followers?.total ?? 0).toLocaleString()}/>
            <Stat icon={Library} label="Your playlists" value={totalPlaylists.toLocaleString()}/>
            <Stat icon={Music2} label="Account type" value={profile.product || "Spotify user"}/>
          </section>
          <section className="mt-12">
            <div className="mb-5 flex items-end justify-between"><div><p className="text-xs font-medium tracking-[.18em] text-[#1ed760]">YOUR LIBRARY</p><h2 className="mt-2 text-2xl font-semibold">Playlists</h2></div><button onClick={() => void loadDashboard()} className="flex items-center gap-2 rounded-lg border border-white/10 px-3 py-2 text-xs muted hover:text-white"><RefreshCw size={14}/> Refresh</button></div>
            {playlists.length ? <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">{playlists.map((playlist) => <a key={playlist.id} href={playlist.external_urls?.spotify || "#"} target="_blank" rel="noreferrer" className="panel group rounded-2xl p-4 transition hover:-translate-y-1 hover:border-[#1ed760]/30"><div className="relative aspect-square overflow-hidden rounded-xl bg-white/5">{playlist.images?.[0]?.url ? <Image src={playlist.images[0].url} alt="" fill unoptimized className="object-cover transition group-hover:scale-105"/> : <div className="grid h-full place-items-center"><Music2 size={38} className="muted"/></div>}<span className="absolute bottom-3 right-3 grid h-10 w-10 place-items-center rounded-full bg-[#1ed760] text-black opacity-0 shadow-xl transition group-hover:opacity-100"><ArrowUpRight size={19}/></span></div><div className="mt-4 truncate font-medium">{playlist.name}</div><div className="mt-1 flex items-center justify-between text-xs muted"><span className="truncate">{playlist.owner?.display_name || "Spotify"}</span><span>{playlist.items?.total ?? playlist.tracks?.total ?? 0} tracks</span></div></a>)}</div> : <div className="panel rounded-2xl p-8 text-center text-sm muted">No playlists were returned for this account.</div>}
            {hasMore && <div className="mt-7 text-center"><button onClick={loadMorePlaylists} disabled={busy} className="rounded-xl border border-white/10 px-5 py-3 text-sm font-medium hover:border-[#1ed760]/40 disabled:opacity-50">{busy ? "Loading…" : "Load more playlists"}</button></div>}
          </section>
        </> : <section className="mt-2 grid gap-4 lg:grid-cols-2">
          <div className="panel rounded-2xl p-6"><div className="flex items-center gap-2 text-sm font-semibold"><Link2 size={17} className="text-[#1ed760]"/> Open a Spotify profile</div><p className="mt-2 text-sm muted">Paste a public Spotify user profile link to validate and open it.</p><form onSubmit={validateProfile} className="mt-5 flex flex-col gap-3 sm:flex-row"><input value={profileUrl} onChange={e=>setProfileUrl(e.target.value)} placeholder="https://open.spotify.com/user/…" className="min-w-0 flex-1 rounded-xl border border-white/10 bg-black/20 px-4 py-3 text-sm outline-none placeholder:text-[#657168] focus:border-[#1ed760]/50"/><button className="rounded-xl bg-white px-5 py-3 text-sm font-semibold text-black hover:bg-[#dce8df]">Validate link</button></form>{validatedUrl && <a href={validatedUrl} target="_blank" rel="noreferrer" className="mt-4 inline-flex items-center gap-2 text-sm text-[#1ed760]">Open validated profile <ExternalLink size={14}/></a>}</div>
          <div className="panel rounded-2xl p-6"><div className="flex items-center gap-2 text-sm font-semibold"><ShieldCheck size={17} className="text-[#1ed760]"/> Privacy by design</div><ul className="mt-4 space-y-3 text-sm muted"><li className="flex gap-2"><Check size={16} className="shrink-0 text-[#1ed760]"/> OAuth PKCE; no Spotify password is collected.</li><li className="flex gap-2"><Check size={16} className="shrink-0 text-[#1ed760]"/> Tokens stay on the Python backend.</li><li className="flex gap-2"><Check size={16} className="shrink-0 text-[#1ed760]"/> Disconnect removes the active server session.</li></ul></div>
        </section>}

        <footer className="mt-16 flex flex-col justify-between gap-3 border-t border-white/10 py-6 text-xs muted sm:flex-row"><span>Spotify Account Dashboard · 2026</span><span>Independent project · Not affiliated with Spotify</span></footer>
      </div>
    </main>
  );
}
