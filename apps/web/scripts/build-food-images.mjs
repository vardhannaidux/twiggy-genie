/**
 * Turns the source images in assets/food/<dish>/ into the files the site serves.
 *
 *   npm run images
 *
 * To add a dish: copy an existing folder, replace the images, edit asset.json, run this.
 * Set "approved" to true only after a person has looked at the images. Until then the
 * site shows its image-free design instead.
 */
import { mkdir, readdir, readFile, writeFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";
import sharp from "sharp";

const root = path.join(path.dirname(fileURLToPath(import.meta.url)), "..");
const assets = path.join(root, "assets/food");
const SHAPES = { desktop: { width: 1600, height: 900 }, mobile: { width: 900, height: 1125 } };

/**
 * Cuts the image to the wanted shape. A tall shape would slice a wide bowl in half, so
 * keepWidth keeps that share of the width and continues the plain backdrop above and below.
 */
async function fit(input, size, { centre = 0.5, keepWidth } = {}) {
  const { width, height } = await sharp(input).metadata();
  const wanted = size.width / size.height;
  const w = Math.round(Math.min(width, Math.max(height * wanted, width * (keepWidth ?? 0))));
  const tall = Math.round(w / wanted);
  const h = Math.min(height, tall);
  const left = Math.round(Math.min(Math.max(width * centre - w / 2, 0), width - w));
  const cut = await sharp(input)
    .extract({ left, top: Math.round((height - h) / 2), width: w, height: h })
    .png()
    .toBuffer();
  if (tall <= h) return cut;

  const top = Math.round((tall - h) / 2);
  const backdrop = await sharp(cut)
    .extend({ top, bottom: tall - h - top, extendWith: "copy" })
    .png()
    .toBuffer();
  const feather = Math.round(h * 0.1);
  const mask = Buffer.from(
    `<svg width="${w}" height="${h}"><defs><linearGradient id="g" x2="0" y2="1">
      <stop offset="0" stop-opacity="0"/><stop offset="${feather / h}"/>
      <stop offset="${1 - feather / h}"/><stop offset="1" stop-opacity="0"/>
    </linearGradient></defs><rect width="100%" height="100%" fill="url(#g)"/></svg>`,
  );
  const soft = await sharp(cut)
    .ensureAlpha()
    .composite([{ input: mask, blend: "dest-in" }])
    .png()
    .toBuffer();
  return sharp(
    await sharp(backdrop)
      .blur(w / 30)
      .png()
      .toBuffer(),
  )
    .composite([{ input: soft, top, left: 0 }])
    .removeAlpha()
    .png()
    .toBuffer();
}

/** Lifts a round bowl off its background, so it can float over any page. The view is never quite a true circle. */
async function cutOut(input, { left, top, width, height }, size) {
  const disc = Buffer.from(`<svg width="${size}" height="${size}"><circle cx="50%" cy="50%" r="49.2%"/></svg>`);
  const square = await sharp(input)
    .extract({ left, top, width, height })
    .resize(size, size, { fill: "fill" })
    .ensureAlpha()
    .composite([{ input: disc, blend: "dest-in" }])
    .png()
    .toBuffer();
  return sharp(square).webp({ quality: 80, effort: 6 }).toBuffer();
}

const manifest = {};
for (const dish of await readdir(assets)) {
  const folder = path.join(assets, dish);
  const asset = JSON.parse(await readFile(path.join(folder, "asset.json"), "utf8"));
  const output = path.join(root, "public/assets/food", dish);
  await mkdir(output, { recursive: true });
  const views = await Promise.all(
    Object.entries(asset.views).map(async ([view, info]) => {
      const cropped = info.crop
        ? await sharp(path.join(folder, info.source)).extract(info.crop).png().toBuffer()
        : await readFile(path.join(folder, info.source));
      const files = {};
      for (const [shape, size] of Object.entries(SHAPES)) {
        const image = sharp(await fit(cropped, size, shape === "mobile" ? info.mobile : undefined)).resize({
          ...size,
          kernel: "lanczos3",
        });
        const buffer = await image.avif({ quality: 52, effort: 6 }).toBuffer();
        files[shape] = `/assets/food/${dish}/${view}-${shape}.avif`;
        await writeFile(path.join(root, "public", files[shape]), buffer);
        console.log(files[shape], `${Math.round(buffer.length / 1024)} KB`);
      }
      return { view, alt: info.alt, ...files };
    }),
  );
  // Only a dish in a round bowl, seen from above, can be cut out.
  const bowl = asset.cutout && `/assets/food/${dish}/bowl.webp`;
  if (bowl) {
    await writeFile(
      path.join(root, "public", bowl),
      await cutOut(path.join(folder, asset.cutout.source), asset.cutout.area, 720),
    );
  }
  manifest[dish] = { dish: asset.dish, approved: asset.approved, disclosure: asset.disclosure, bowl, views };
}
await writeFile(path.join(root, "src/lib/food-images.json"), JSON.stringify(manifest, null, 2) + "\n");
