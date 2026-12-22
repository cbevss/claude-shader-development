// A 256x1 gradient texture and the pattern it remaps, shared by the ShaderMaterial and TSL versions.
import { Color, DataTexture, LinearFilter, RepeatWrapping, ClampToEdgeWrapping, SRGBColorSpace } from 'three';

export function gradientRamp(stops, size = 256) {
  const data = new Uint8Array(size * 4);
  const colours = stops.map((hex) => new Color(hex));
  const scratch = new Color();
  for (let i = 0; i < size; i++) {
    const t = (i / (size - 1)) * (colours.length - 1);
    const k = Math.min(Math.floor(t), colours.length - 2);
    scratch.copy(colours[k]).lerp(colours[k + 1], t - k);   // blend in linear light
    const hex = scratch.getHex(SRGBColorSpace);             // store as sRGB for 8-bit precision
    data.set([(hex >> 16) & 255, (hex >> 8) & 255, hex & 255, 255], i * 4);
  }
  const texture = new DataTexture(data, size, 1);
  texture.colorSpace = SRGBColorSpace;                      // the GPU decodes to linear on sampling
  texture.magFilter = texture.minFilter = LinearFilter;
  texture.wrapS = texture.wrapT = ClampToEdgeWrapping;
  texture.needsUpdate = true;
  return texture;
}

// Greyscale diagonal bands that tile exactly, standing in for a mask or brushed-metal photograph.
export function bandTexture(size = 256) {
  const data = new Uint8Array(size * size * 4);
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      const u = x / size;
      const v = y / size;
      const value = 0.5 + 0.32 * Math.sin(2 * Math.PI * (3 * u + v)) + 0.18 * Math.sin(2 * Math.PI * (7 * v - 2 * u));
      const byte = Math.round(value * 255);
      data.set([byte, byte, byte, 255], (y * size + x) * 4);
    }
  }
  const texture = new DataTexture(data, size, size);        // data map: leave colorSpace unset
  texture.wrapS = texture.wrapT = RepeatWrapping;
  texture.magFilter = texture.minFilter = LinearFilter;
  texture.needsUpdate = true;
  return texture;
}
