# Cinematch (frontend + login, Cloudflare Pages + D1)

1. `npm install`
2. `npx wrangler d1 create cinematch-db`, lalu tempel `database_id` ke `wrangler.toml`
3. `npx wrangler d1 execute cinematch-db --local --file=schema.sql` (lokal) dan `--remote` (produksi)
4. Jalankan lokal: `npm run preview`
5. Deploy: `npm run build && npx wrangler pages deploy dist`

## Menyambung ke backend rekomendasi
Ubah hanya fungsi `getRecommendations` di `src/api.js`. Fungsi itu harus mengembalikan array film
berurutan (id, title, year, directors, genres, cast, synopsis, rating, poster). Sekarang isinya
rekomendasi cold start berbasis genre dari `public/films.json` (sampel 9 film dari TMDYFlix).
Untuk data penuh, buat films.json kecil dari TMDYFlix (gabung lewat slug dari kolom url).
