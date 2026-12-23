shader_type canvas_item;

uniform sampler2D normal_tex : filter_nearest, repeat_disable;
uniform sampler2D material_tex : filter_nearest, repeat_disable;
uniform bool use_material = false;
uniform float yaw_deg = 0.0;
uniform vec3 light_dir = vec3(-0.45, -0.55, 0.70);
uniform vec3 fill_dir = vec3(0.45, 0.60, 0.30);
uniform float ambient = 0.72;
uniform float diffuse = 0.56;
uniform float ao_mix = 0.34;
uniform float fill = 0.14;
uniform float spec_strength = 0.52;
uniform float rim_strength = 0.11;
uniform float shade_steps = 18.0;
uniform float glow_strength = 0.48;

void fragment() {
	vec4 base = texture(TEXTURE, UV);
	vec4 nrm = texture(normal_tex, UV);
	vec4 props = vec4(0.0, 0.64, 0.0, 1.0);
	if (use_material) {
		props = texture(material_tex, UV);
	}
	float metallic = clamp(props.r, 0.0, 1.0);
	float roughness = clamp(props.g, 0.08, 1.0);
	float emissive = clamp(props.b, 0.0, 1.0);

	vec2 nxy = nrm.rg * 2.0 - 1.0;
	float nz = clamp(nrm.b * 2.0 - 1.0, -1.0, 1.0);
	float th = radians(yaw_deg);
	float c = cos(th);
	float s = sin(th);
	vec2 ns = vec2(nxy.x * c - nxy.y * s, nxy.x * s + nxy.y * c);
	vec3 n3 = vec3(ns, nz);

	vec3 L = normalize(light_dir);
	vec3 F = normalize(fill_dir);
	float ndl_raw = max(dot(n3, L), 0.0);
	float ndl_wrap = clamp((dot(n3, L) + 0.25) / 1.25, 0.0, 1.0);
	float ndl = mix(ndl_wrap, ndl_raw, 0.75);
	float ndf = max(dot(n3, F), 0.0);
	vec3 H = normalize(L + vec3(0.0, 0.0, 1.0));

	float spec_power = mix(5.0, 52.0, 1.0 - roughness);
	float spec_amt = spec_strength * mix(0.20, 1.0, metallic) * (1.0 - roughness * 0.25);
	float spec = pow(max(dot(n3, H), 0.0), spec_power) * spec_amt * smoothstep(0.05, 0.55, nz);
	vec3 spec_col = mix(vec3(1.0, 0.95, 0.85), base.rgb * 1.5 + vec3(0.12), metallic);

	float rim = pow(1.0 - clamp(nz, 0.0, 1.0), 2.2) * rim_strength;

	float shade_raw = ambient + diffuse * ndl;
	float stepped = floor(shade_raw * shade_steps + 0.5) / shade_steps;
	float ao = 1.0 - ao_mix + ao_mix * nrm.a;

	vec3 color = base.rgb * stepped * ao * (1.0 - 0.18 * metallic);
	color += vec3(0.05, 0.07, 0.10) * ndf * fill;
	vec3 env_col = mix(vec3(0.08, 0.10, 0.12), vec3(0.42, 0.50, 0.58), clamp(nz * 0.5 + 0.5, 0.0, 1.0));
	color += env_col * metallic * (0.12 + 0.20 * ndl) * ao;
	color += vec3(0.55, 0.68, 0.80) * rim;
	color += spec_col * spec * ao;

	float heuristic = smoothstep(1.5, 2.2, base.b / max(base.r, 0.02)) * smoothstep(0.25, 0.45, base.g);
	float glow = use_material ? emissive : heuristic;
	color += vec3(0.10, 0.48, 0.62) * glow * glow_strength * (0.75 + 0.25 * ndl);

	color *= mix(vec3(0.96, 0.98, 1.02), vec3(1.03, 1.00, 0.96), ndl);
	COLOR = vec4(clamp(color, 0.0, 1.0), base.a);
}
