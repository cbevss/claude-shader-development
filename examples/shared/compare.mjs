// Browser-side image comparison used by the parity checks.
export async function pixelsOf(dataURL) {
  const image = new Image();
  image.src = dataURL;
  await image.decode();
  const canvas = new OffscreenCanvas(image.width, image.height);
  const context = canvas.getContext('2d');
  context.drawImage(image, 0, 0);
  return context.getImageData(0, 0, image.width, image.height).data;
}

// Differences in 8-bit code values over the RGB channels. skipBackground ignores pixels of image `a`
// that equal its top-left pixel.
export async function difference(a, b, { skipBackground = false } = {}) {
  if (a.length !== b.length) throw new Error('images differ in size');
  let max = 0;
  let total = 0;
  let over2 = 0;
  let count = 0;
  for (let i = 0; i < a.length; i += 4) {
    if (skipBackground && a[i] === a[0] && a[i + 1] === a[1] && a[i + 2] === a[2]) continue;
    count++;
    let worst = 0;
    for (let c = 0; c < 3; c++) {
      const d = Math.abs(a[i + c] - b[i + c]);
      total += d;
      worst = Math.max(worst, d);
    }
    max = Math.max(max, worst);
    if (worst > 2) over2++;
  }
  return { maxDifference: max, meanDifference: Number((total / (count * 3)).toFixed(4)), pixelsOver2: over2, pixels: count };
}
