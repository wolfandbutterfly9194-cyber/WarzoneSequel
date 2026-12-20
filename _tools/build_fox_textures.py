import bpy, math, os

tex_dir = os.path.abspath("assets/textures")
os.makedirs(tex_dir, exist_ok=True)
W = H = 512

def hash2(ix, iy, seed):
    n = (ix * 374761393 + iy * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    n = (n ^ (n >> 13)) * 1274126177 & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0

def tile_noise(u, v, freq, seed):
    x = u * freq; y = v * freq
    ix = int(math.floor(x)); iy = int(math.floor(y))
    fx = x - ix; fy = y - iy
    sx = fx * fx * (3.0 - 2.0 * fx); sy = fy * fy * (3.0 - 2.0 * fy)
    ix0 = ix % freq; ix1 = (ix + 1) % freq
    iy0 = iy % freq; iy1 = (iy + 1) % freq
    a = hash2(ix0, iy0, seed); b = hash2(ix1, iy0, seed)
    c = hash2(ix0, iy1, seed); d = hash2(ix1, iy1, seed)
    return (a + (b - a) * sx) + ((c + (d - c) * sx) - (a + (b - a) * sx)) * sy

def fbm(u, v, base_f, octaves, seed):
    val = 0.0; amp = 0.5; freq = base_f; norm = 0.0
    for o in range(octaves):
        val += amp * tile_noise(u, v, freq, seed + o * 31)
        norm += amp; amp *= 0.5; freq *= 2
    return val / norm

def save_pbr_pair(prefix, albedo_fn, bump_strength=5.5):
    alb_img = bpy.data.images.new(prefix + "_alb", width=W, height=H, alpha=True)
    nrm_img = bpy.data.images.new(prefix + "_nrm", width=W, height=H, alpha=True)
    alb_px = [0.0] * (W * H * 4)
    h_map = [0.0] * (W * H)

    for py in range(H):
        v = py / float(H)
        for px in range(W):
            u = px / float(W)
            r, g, b, h_val = albedo_fn(u, v)
            idx = py * W + px
            h_map[idx] = h_val
            alb_px[idx*4 + 0] = max(0.0, min(1.0, r))
            alb_px[idx*4 + 1] = max(0.0, min(1.0, g))
            alb_px[idx*4 + 2] = max(0.0, min(1.0, b))
            alb_px[idx*4 + 3] = max(0.05, min(0.98, h_val))

    alb_img.pixels = alb_px
    alb_img.filepath_raw = os.path.join(tex_dir, f"{prefix}_albedo.png")
    alb_img.file_format = 'PNG'
    alb_img.save()

    nrm_px = [0.0] * (W * H * 4)
    for py in range(H):
        ym = (py - 1) % H; yp = (py + 1) % H
        for px in range(W):
            xm = (px - 1) % W; xp = (px + 1) % W
            dx = (h_map[py * W + xp] - h_map[py * W + xm]) * bump_strength
            dy = (h_map[yp * W + px] - h_map[ym * W + px]) * bump_strength
            nx, ny, nz = -dx, -dy, 1.0
            inv_l = 1.0 / math.sqrt(nx*nx + ny*ny + nz*nz)
            idx = py * W + px
            nrm_px[idx*4 + 0] = nx * inv_l * 0.5 + 0.5
            nrm_px[idx*4 + 1] = ny * inv_l * 0.5 + 0.5
            nrm_px[idx*4 + 2] = nz * inv_l * 0.5 + 0.5
            nrm_px[idx*4 + 3] = 0.88

    nrm_img.pixels = nrm_px
    nrm_img.filepath_raw = os.path.join(tex_dir, f"{prefix}_normal.png")
    nrm_img.file_format = 'PNG'
    nrm_img.save()

def gen_blacksand(u, v):
    n_macro = fbm(u, v, 6, 4, 11)
    pebble = tile_noise(u, v, 48, 19) * 0.6 + tile_noise(u, v, 96, 23) * 0.4
    ripple = math.sin((u * 8.0 + n_macro * 1.6) * math.pi * 2.0) * 0.5 + 0.5
    h = n_macro * 0.40 + ripple * 0.25 + pebble * 0.35
    base = 0.08 + n_macro * 0.14 + pebble * 0.22
    return (base * 0.90, base * 0.95, base * 1.06, h)

def gen_tundra(u, v):
    clump = fbm(u, v, 6, 4, 41)
    patch = fbm(u, v, 16, 3, 53)
    blade = tile_noise(u, v, 64, 61)
    h = clump * 0.45 + patch * 0.35 + blade * 0.20
    # High-contrast Aleutian moss clumps, dark peat crevices & golden-brown lichen
    r = 0.14 + clump * 0.28 + blade * 0.12
    g = 0.24 + clump * 0.38 + patch * 0.14
    b = 0.10 + clump * 0.14 + blade * 0.05
    if patch > 0.58:
        t = (patch - 0.58) / 0.42
        r += t * 0.26; g += t * 0.14; b += t * 0.04
    elif clump < 0.36:
        # Dark wet peat soil crevices between moss hummocks
        t = (0.36 - clump) / 0.36
        r *= (1.0 - t * 0.55); g *= (1.0 - t * 0.55); b *= (1.0 - t * 0.55)
    return (r, g, b, h)

def gen_basalt(u, v):
    strata = fbm(u, v, 6, 4, 71)
    ridge = 1.0 - abs(math.sin((u * 10.0 + strata * 2.2) * math.pi))
    crack = 1.0 - max(0.0, min(1.0, (abs(math.cos((v * 8.0 + strata * 1.7) * math.pi)) - 0.05) / 0.20))
    grit = tile_noise(u, v, 64, 83)
    h = strata * 0.50 + ridge * 0.35 - crack * 0.45 + grit * 0.20
    shade = 0.16 + strata * 0.28 + ridge * 0.22 - crack * 0.18 + grit * 0.08
    return (shade * 0.94, shade * 0.97, shade * 1.06, h)

def gen_snow(u, v):
    drift = fbm(u, v, 6, 4, 97)
    sastrugi = abs(math.sin((u * 10.0 + drift * 1.5) * math.pi))
    sparkle = tile_noise(u, v, 96, 103)
    h = drift * 0.55 + sastrugi * 0.30 + sparkle * 0.15
    c = 0.72 + drift * 0.22 + sastrugi * 0.10
    return (c * 0.90, c * 0.95, min(1.0, c * 1.04), h)

save_pbr_pair("fox_blacksand", gen_blacksand, 4.5)
save_pbr_pair("fox_tundra",    gen_tundra,    5.8)
save_pbr_pair("fox_basalt",    gen_basalt,    6.8)
save_pbr_pair("fox_snow",      gen_snow,      3.8)
print("SUCCESS: Regenerated high-contrast RGBA8 Aleutian PBR textures!")