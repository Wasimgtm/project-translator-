// qr.js - a small QR code generator, so the About screen can show a QR code
// of the site's own link without sending anything to an outside service.
//
// It follows the QR code standard (ISO/IEC 18004):
//   byte mode, error correction level M (about 15% of the code can be
//   damaged and it still scans), versions 1-10 (up to 213 bytes of text).
//
// Usage:  QR.svg("https://example.com/")  ->  "<svg ...>...</svg>"

const QR = (() => {
  // Error-correction codewords per block and number of blocks, level M,
  // for versions 1..10 (index 0 is unused). From the QR standard's tables.
  const ECC_PER_BLOCK = [0, 10, 16, 26, 18, 24, 16, 18, 22, 22, 26];
  const NUM_BLOCKS = [0, 1, 1, 1, 2, 2, 4, 4, 4, 5, 5];

  // How many modules (squares) of a version can hold data.
  function rawModules(ver) {
    let r = (16 * ver + 128) * ver + 64;
    if (ver >= 2) {
      const n = Math.floor(ver / 7) + 2;     // alignment patterns per row
      r -= (25 * n - 10) * n - 55;
      if (ver >= 7) r -= 36;                 // version information
    }
    return r;
  }
  const dataCodewords = (ver) =>
    Math.floor(rawModules(ver) / 8) - ECC_PER_BLOCK[ver] * NUM_BLOCKS[ver];

  // ---- Reed-Solomon error correction (arithmetic in GF(256), 0x11D) ----
  function gfMul(x, y) {
    let z = 0;
    for (let i = 7; i >= 0; i--) {
      z = (z << 1) ^ ((z >>> 7) * 0x11d);
      z ^= ((y >>> i) & 1) * x;
    }
    return z;
  }
  function rsDivisor(degree) {
    const result = new Array(degree).fill(0);
    result[degree - 1] = 1;
    let root = 1;
    for (let i = 0; i < degree; i++) {
      for (let j = 0; j < degree; j++) {
        result[j] = gfMul(result[j], root);
        if (j + 1 < degree) result[j] ^= result[j + 1];
      }
      root = gfMul(root, 0x02);
    }
    return result;
  }
  function rsRemainder(data, divisor) {
    const result = divisor.map(() => 0);
    for (const b of data) {
      const factor = b ^ result.shift();
      result.push(0);
      divisor.forEach((coef, i) => (result[i] ^= gfMul(coef, factor)));
    }
    return result;
  }

  // Centres of the small alignment squares.
  function alignPositions(ver, size) {
    if (ver === 1) return [];
    const n = Math.floor(ver / 7) + 2;
    const step = Math.ceil((ver * 4 + 4) / (n * 2 - 2)) * 2;
    const res = [6];
    for (let p = size - 7; res.length < n; p -= step) res.splice(1, 0, p);
    return res;
  }

  // The 8 mask patterns. A mask flips some data squares so the code has
  // no big blank areas; the one with the lowest "penalty" is chosen.
  const MASKS = [
    (x, y) => (x + y) % 2 === 0,
    (x, y) => y % 2 === 0,
    (x, y) => x % 3 === 0,
    (x, y) => (x + y) % 3 === 0,
    (x, y) => (Math.floor(x / 3) + Math.floor(y / 2)) % 2 === 0,
    (x, y) => ((x * y) % 2) + ((x * y) % 3) === 0,
    (x, y) => (((x * y) % 2) + ((x * y) % 3)) % 2 === 0,
    (x, y) => (((x + y) % 2) + ((x * y) % 3)) % 2 === 0,
  ];

  // Returns the QR code as a square array of booleans (true = dark).
  function encode(text) {
    // 1. Pick the smallest version that fits the text.
    const bytes = Array.from(new TextEncoder().encode(text));
    let ver = 1;
    while (ver <= 10 && 4 + (ver <= 9 ? 8 : 16) + bytes.length * 8 > dataCodewords(ver) * 8) ver++;
    if (ver > 10) throw new Error("Text too long for this QR generator");

    // 2. Data bits: mode "byte" (0100), length, the bytes, then padding.
    const bits = [];
    const put = (val, n) => { for (let i = n - 1; i >= 0; i--) bits.push((val >>> i) & 1); };
    put(0b0100, 4);
    put(bytes.length, ver <= 9 ? 8 : 16);
    bytes.forEach((b) => put(b, 8));
    const capacity = dataCodewords(ver) * 8;
    put(0, Math.min(4, capacity - bits.length));
    put(0, (8 - (bits.length % 8)) % 8);
    for (let pad = 0xec; bits.length < capacity; pad ^= 0xec ^ 0x11) put(pad, 8);
    const data = [];
    for (let i = 0; i < bits.length; i += 8) {
      let b = 0;
      for (let j = 0; j < 8; j++) b = (b << 1) | bits[i + j];
      data.push(b);
    }

    // 3. Split into blocks, add error correction, interleave the blocks.
    const numBlocks = NUM_BLOCKS[ver], eccLen = ECC_PER_BLOCK[ver];
    const rawCodewords = Math.floor(rawModules(ver) / 8);
    const numShort = numBlocks - (rawCodewords % numBlocks);
    const shortLen = Math.floor(rawCodewords / numBlocks);
    const divisor = rsDivisor(eccLen);
    const blocks = [];
    for (let i = 0, k = 0; i < numBlocks; i++) {
      const dat = data.slice(k, k + shortLen - eccLen + (i < numShort ? 0 : 1));
      k += dat.length;
      const ecc = rsRemainder(dat, divisor);
      if (i < numShort) dat.push(0);         // placeholder, skipped below
      blocks.push(dat.concat(ecc));
    }
    const codewords = [];
    for (let i = 0; i < blocks[0].length; i++) {
      blocks.forEach((b, j) => {
        if (i !== shortLen - eccLen || j >= numShort) codewords.push(b[i]);
      });
    }

    // 4. Draw the fixed patterns.
    const size = ver * 4 + 17;
    const grid = () => Array.from({ length: size }, () => new Array(size).fill(false));
    const mod = grid(), isFn = grid();
    const set = (x, y, dark) => { mod[y][x] = dark; isFn[y][x] = true; };

    for (let i = 0; i < size; i++) {                       // timing lines
      set(6, i, i % 2 === 0);
      set(i, 6, i % 2 === 0);
    }
    const finder = (cx, cy) => {                           // big corner squares
      for (let dy = -4; dy <= 4; dy++) {
        for (let dx = -4; dx <= 4; dx++) {
          const d = Math.max(Math.abs(dx), Math.abs(dy)), x = cx + dx, y = cy + dy;
          if (x >= 0 && x < size && y >= 0 && y < size) set(x, y, d !== 2 && d !== 4);
        }
      }
    };
    finder(3, 3);
    finder(size - 4, 3);
    finder(3, size - 4);

    const pos = alignPositions(ver, size);                 // alignment squares
    const last = pos.length - 1;
    pos.forEach((a, i) => pos.forEach((b, j) => {
      if ((i === 0 && j === 0) || (i === 0 && j === last) || (i === last && j === 0)) return;
      for (let dy = -2; dy <= 2; dy++) {
        for (let dx = -2; dx <= 2; dx++) set(a + dx, b + dy, Math.max(Math.abs(dx), Math.abs(dy)) !== 1);
      }
    }));

    // Format information: error level M (00) + mask number, with its own
    // error correction (BCH code 0x537), XOR 0x5412.
    const drawFormat = (target, mask) => {
      const data5 = (0 << 3) | mask;
      let rem = data5;
      for (let i = 0; i < 10; i++) rem = (rem << 1) ^ ((rem >>> 9) * 0x537);
      const f = ((data5 << 10) | rem) ^ 0x5412;
      const bit = (i) => ((f >>> i) & 1) === 1;
      const put2 = (x, y, d) => { target[y][x] = d; isFn[y][x] = true; };
      for (let i = 0; i <= 5; i++) put2(8, i, bit(i));
      put2(8, 7, bit(6));
      put2(8, 8, bit(7));
      put2(7, 8, bit(8));
      for (let i = 9; i < 15; i++) put2(14 - i, 8, bit(i));
      for (let i = 0; i < 8; i++) put2(size - 1 - i, 8, bit(i));
      for (let i = 8; i < 15; i++) put2(8, size - 15 + i, bit(i));
      put2(8, size - 8, true);                             // the "dark module"
    };
    drawFormat(mod, 0);                                    // reserve the area

    if (ver >= 7) {                                        // version information
      let rem = ver;
      for (let i = 0; i < 12; i++) rem = (rem << 1) ^ ((rem >>> 11) * 0x1f25);
      const v = (ver << 12) | rem;
      for (let i = 0; i < 18; i++) {
        const d = ((v >>> i) & 1) === 1;
        const a = size - 11 + (i % 3), b = Math.floor(i / 3);
        set(a, b, d);
        set(b, a, d);
      }
    }

    // 5. Place the codewords in a zig-zag, two columns at a time.
    let i = 0;
    for (let right = size - 1; right >= 1; right -= 2) {
      if (right === 6) right = 5;                          // skip the timing column
      for (let vert = 0; vert < size; vert++) {
        for (let j = 0; j < 2; j++) {
          const x = right - j;
          const upward = ((right + 1) & 2) === 0;
          const y = upward ? size - 1 - vert : vert;
          if (!isFn[y][x] && i < codewords.length * 8) {
            mod[y][x] = ((codewords[i >>> 3] >>> (7 - (i & 7))) & 1) === 1;
            i++;
          }
        }
      }
    }

    // 6. Try all 8 masks and keep the one with the lowest penalty.
    let best = null, bestScore = Infinity;
    MASKS.forEach((fnMask, m) => {
      const t = mod.map((row, y) => row.map((d, x) => (!isFn[y][x] && fnMask(x, y) ? !d : d)));
      drawFormat(t, m);
      const score = penalty(t);
      if (score < bestScore) { best = t; bestScore = score; }
    });
    return best;
  }

  // Penalty rules from the standard: long runs of one colour, 2x2 blocks,
  // patterns that look like the corner squares, and too much dark or light.
  function penalty(m) {
    const size = m.length;
    let score = 0, dark = 0;
    const lines = [];
    for (let y = 0; y < size; y++) lines.push(m[y]);
    for (let x = 0; x < size; x++) lines.push(m.map((row) => row[x]));
    const finderLike = [
      "10111010000", "00001011101",
    ];
    for (const line of lines) {
      let run = 1;
      for (let k = 1; k <= size; k++) {
        if (k < size && line[k] === line[k - 1]) run++;
        else { if (run >= 5) score += 3 + (run - 5); run = 1; }
      }
      const s = "0000" + line.map((d) => (d ? "1" : "0")).join("") + "0000";
      for (const p of finderLike) {
        for (let k = s.indexOf(p); k !== -1; k = s.indexOf(p, k + 1)) score += 40;
      }
    }
    for (let y = 0; y < size; y++) {
      for (let x = 0; x < size; x++) {
        if (m[y][x]) dark++;
        if (x < size - 1 && y < size - 1 &&
            m[y][x] === m[y][x + 1] && m[y][x] === m[y + 1][x] && m[y][x] === m[y + 1][x + 1]) score += 3;
      }
    }
    const total = size * size;
    score += (Math.ceil(Math.abs(dark * 20 - total * 10) / total) - 1) * 10;
    return score;
  }

  // Draw the code as an SVG image (with the white "quiet zone" border).
  function svg(text, { dark = "#1F1A17", light = "#FFFFFF" } = {}) {
    const m = encode(text);
    const border = 4, size = m.length + border * 2;
    let path = "";
    m.forEach((row, y) => row.forEach((d, x) => {
      if (d) path += `M${x + border},${y + border}h1v1h-1z`;
    }));
    return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${size} ${size}" ` +
      `shape-rendering="crispEdges" role="img" aria-label="QR code for ${text.replace(/[<>&"]/g, "")}">` +
      `<rect width="${size}" height="${size}" fill="${light}"/><path d="${path}" fill="${dark}"/></svg>`;
  }

  return { encode, svg };
})();
