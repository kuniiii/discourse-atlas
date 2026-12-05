// Secrets are not in wrangler.jsonc, so `wrangler types` cannot see them. Set with:
//   wrangler secret put JEV_API_KEY
//   wrangler secret put VISITOR_SALT    (any long random string; live calls are off until it is set)
declare namespace Cloudflare {
  interface Env {
    JEV_API_KEY: string;
    VISITOR_SALT: string;
  }
}
interface Env {
  JEV_API_KEY: string;
  VISITOR_SALT: string;
}
