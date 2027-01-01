// Cloudflare Pages Functions: フォーム送信を受け取り、通知先（Webhook）へ転送する。
// 公開前に Cloudflare Pages の環境変数 FORM_WEBHOOK_URL を設定する（Discord/Slack/Google Apps Script など）。
// URLやトークンはコードやチャットに書かず、Cloudflareの管理画面で設定すること。
const LIMIT = 5000;
const KINDS = { shop: "掲載・PR申込", creator: "インフルエンサー登録", contact: "お問い合わせ" };

export async function onRequestPost({ request, env }) {
  const fd = await request.formData();
  if (fd.get("website")) return new Response("ok");           // 迷惑投稿対策（見えない入力欄）
  if (fd.get("privacy") !== "yes") return new Response("privacy required", { status: 400 });
  const kind = KINDS[fd.get("kind")] ? fd.get("kind") : "contact";
  const data = {};
  for (const [k, v] of fd.entries()) {
    if (["website", "privacy", "kind"].includes(k)) continue;
    data[k] = String(v).slice(0, LIMIT);
  }
  if (!env.FORM_WEBHOOK_URL) return new Response("not configured", { status: 503 });
  const lines = Object.entries(data).map(([k, v]) => `・${k}: ${v}`).join("\n");
  const res = await fetch(env.FORM_WEBHOOK_URL, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ content: `【ヨリミチ】${KINDS[kind]}\n${lines}`.slice(0, 1900), kind, data, at: new Date().toISOString() }),
  });
  return new Response(res.ok ? "ok" : "forward failed", { status: res.ok ? 200 : 502 });
}
