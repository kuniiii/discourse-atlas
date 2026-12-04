// Secrets are not in wrangler.jsonc, so `wrangler types` cannot see them. Set with: wrangler secret put JEV_API_KEY
declare namespace Cloudflare {
  interface Env {
    JEV_API_KEY: string;
  }
}
interface Env {
  JEV_API_KEY: string;
}
