import bpy, math, os, random

tex_dir = os.path.abspath("assets/textures")
os.makedirs(tex_dir, exist_ok=True)

def hash2(ix, iy, seed):
    n = (ix * 374761393 + iy * 668265263 + seed * 1442695041) & 0x7fffffff
    n = (n ^ (n >> 13)) * 1274126177 & 0x7fffffff
    return ((n ^ (n >> 16)) & 0x7fffffff) / float(0x7fffffff)

def tile_noise(u, v, period, seed):
    x = u * period; y = v * period
    x0 = int(math.floor(x)); y0 = int(math.floor(y))
    fx = x - x0; fy = y - y0
    sx = fx * fx * (3.0 - 2.0 * fx); sy = fy * fy * (3.0 - 2.0 * fy)
    ix0 = x0 % period; ix1 = (x0 + 1) % period
    iy0 = y0 % period; iy1 = (y0 + 1) % period
    v00 = hash2(ix0, iy0, seed); v10 = hash2(ix1, iy0, seed)
    v01 = hash2(ix0, iy1, seed); v11 = hash2(ix1, iy1, seed)
    return (v00*(1-sx) + v10*sx)*(1-sy) + (v01*(1-sx) + v11*sx)*sy

def fbm_tile(u, v, base_p, octaves, seed):
    val = 0.0; amp = 0.5; freq = base_p; norm = 0.0
    for o in range(octaves):
        val += tile_noise(u, v, freq, seed + o * 31) * amp
        norm += amp; amp *= 0.5; freq *= 2
    return val / norm

def save_img(name, w, h, pixels, is_data=False):
    img = bpy.data.images.new(name, width=w, height=h, alpha=True)
    img.colorspace_settings.name = 'Non-Color' if is_data else 'sRGB'
    img.pixels = pixels; p = os.path.join(tex_dir, f"{name}.png")
    img.filepath_raw = p; img.file_format = 'PNG'; img.save()

W = 512
h_sand = [0.5] * (W * W); c_sand = [0.0] * (W * W * 4); c_cliff = [0.0] * (W * W * 4)

for y in range(W):
    v = y / float(W)
    for x in range(W):
        u = x / float(W)
        # Organic multi-octave desert soil + wind ripples + scattered desert gravel
        macro = fbm_tile(u, v, 4, 4, 101)
        detail = fbm_tile(u, v, 16, 3, 202)
        pebble = 1.0 if tile_noise(u, v, 64, 303) > 0.86 else 0.0
        warp = (macro - 0.5) * 0.25
        ripple = math.sin((u + warp) * math.tau * 18.0 + math.sin((v + warp) * math.tau * 4.0) * 1.4) * 0.05

        hv = 0.45 + macro * 0.25 + detail * 0.15 + ripple + pebble * 0.15
        h_sand[y * W + x] = hv
        idx = (y * W + x) * 4

        # Rich warm Arizona sandstone/ochre palette (no harsh grid pattern!)
        t = clamp_v = max(0.0, min(1.0, macro * 0.7 + detail * 0.3 + ripple))
        r = 0.68 + t * 0.18 - pebble * 0.14
        g = 0.49 + t * 0.15 - pebble * 0.12
        b = 0.31 + t * 0.11 - pebble * 0.09
        c_sand[idx], c_sand[idx+1], c_sand[idx+2], c_sand[idx+3] = r, g, b, 1.0

        # Stratified red-brown canyon cliff rock with horizontal sedimentary bands
        strata = math.sin((v * 14.0 + macro * 2.2) * math.pi) * 0.5 + 0.5
        rock_n = fbm_tile(u, v, 8, 4, 404)
        cr = 0.36 + strata * 0.16 + rock_n * 0.14
        cg = 0.21 + strata * 0.09 + rock_n * 0.09
        cb = 0.14 + strata * 0.06 + rock_n * 0.06
        c_cliff[idx], c_cliff[idx+1], c_cliff[idx+2], c_cliff[idx+3] = cr, cg, cb, 1.0

norm = [0.0] * (W * W * 4)
for y in range(W):
    for x in range(W):
        l = h_sand[y * W + ((x - 1) % W)]; r = h_sand[y * W + ((x + 1) % W)]
        u = h_sand[((y - 1) % W) * W + x]; d = h_sand[((y + 1) % W) * W + x]
        dx, dy, dz = (l - r) * 3.8, (u - d) * 3.8, 1.0
        inv = 1.0 / math.sqrt(dx*dx + dy*dy + dz*dz)
        idx = (y * W + x) * 4
        norm[idx], norm[idx+1], norm[idx+2], norm[idx+3] = dx*inv*0.5+0.5, dy*inv*0.5+0.5, dz*inv*0.5+0.5, 1.0

save_img("desert_sand_albedo", W, W, c_sand, False)
save_img("desert_cliff_albedo", W, W, c_cliff, False)
save_img("desert_normal", W, W, norm, True)
print("SUCCESS: 512x512 seamless organic Arizona desert & cliff textures generated!")