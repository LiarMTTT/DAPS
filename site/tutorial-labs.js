// Standalone projections for the tutorial. All interaction stays inside the returned element.
(() => {
  'use strict';
  const ink = '#202631';
  const guide = '#67717a';
  const dot = ([x,y], radius = 3) =>
    `<circle cx="${x}" cy="${y}" r="${radius}" stroke="${ink}" stroke-width="1.35" fill="#ffed39"/>`;
  const label = (x, y, text, anchor = 'middle') =>
    `<text x="${x}" y="${y}" fill="${ink}" text-anchor="${anchor}" font-size="13" font-weight="600">${text}</text>`;
  const polygon = (points, fill, width = 1) =>
    `<polygon points="${points.join(' ')}" fill="${fill}" stroke="${ink}" stroke-width="${width}" stroke-linejoin="round"/>`;
  const round = n => Math.round(n * 100) / 100;
  const arrow = `<path d="M151 56h20m-6-6 6 6-6 6" fill="none" stroke="${ink}" stroke-width="1.7"/>`;

  // A single orthographic camera for both sides of the comparison.
  const sinA = Math.sin(0.58), cosA = Math.cos(0.58);
  const sinB = Math.sin(0.43), cosB = Math.cos(0.43);
  function project([x, y, z], cx, scale) {
    const u = cosA * x - sinA * y;
    const v = sinA * x + cosA * y;
    return [round(cx + scale * u), round(56 + scale * (sinB * v - cosB * z))];
  }

  // Both solids are convex and consistently wound, so backface removal suffices.
  function solid({vertices, faces}, cx, scale, tint, width, corners = false) {
    const points = vertices.map(p => project(p, cx, scale));
    const visible = new Set();
    let svg = '';
    for (const face of faces) {
      const [p, q, r] = face.map(i => vertices[i]);
      const [a,b,c] = q.map((v,i) => v - p[i]);
      const [d,e,f] = r.map((v,i) => v - p[i]);
      const normal = [b*f-c*e, c*d-a*f, a*e-b*d];
      const [x,y,z] = normal.map(v => v / Math.hypot(...normal));
      if ((sinA*x + cosA*y) * cosB + sinB*z <= 0) continue;
      const light = 0.33 * (0.83*z + 0.46*y - 0.32*x);
      const fill = tint.map(n => Math.round(n + Math.abs(light) * ((light > 0 ? 255 : 0) - n)));
      svg += polygon(face.map(i => points[i]), `rgb(${fill})`, width);
      if (corners) face.forEach(i => visible.add(i));
    }
    return svg + [...visible].map(i => dot(points[i], 2.7)).join('');
  }

  function cylinder(n) {
    const ring = Array.from({length: n}, (_, i) => {
      const a = i * Math.PI * 2 / n - Math.PI / 2;
      return [Math.cos(a), Math.sin(a)];
    });
    const vertices = [0.71, -0.71].flatMap(z => ring.map(([x,y]) => [x,y,z]));
    const cap = ring.map((_,i) => i);
    const faces = [cap, cap.map(i => i+n).reverse()];
    cap.forEach(i => {
      const j = (i+1) % n;
      faces.push([i, i+n, j+n, j]);
    });
    const flat = ring.map(([x,y]) => [round(80+45*x), round(56+45*y)]);
    const triangles = 2*n + 2*(n-2); // Quad sides, two n-gons, no center vertices.
    return polygon(flat, '#e0d8ff', 1.5) +
      `<circle cx="80" cy="56" r="45" fill="none" stroke="${guide}" stroke-dasharray="3 3"/>` +
      flat.map(p => dot(p, n > 24 ? 1.8 : 2.7)).join('') + arrow +
      solid({vertices,faces}, 244, 46, [203,189,255], n > 20 ? 0.8 : 1.1) +
      label(80,129,`俯视 · ${n} 边形`) + label(244,129,`封闭圆柱 · ${triangles} 三角面`);
  }

  const cube = {
    vertices: [[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]],
    faces: [[0,3,2,1],[4,5,6,7],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]]
  };
  const mean = points => [0,1,2].map(k => points.reduce((s,p) => s+p[k], 0) / points.length);

  // Catmull–Clark for a closed two-manifold. Store old edge midpoints separately
  // from the new edge points used in the child quads.
  function subdivide({vertices, faces}) {
    const centers = faces.map(face => mean(face.map(i => vertices[i])));
    const edges = new Map();
    const adjacent = vertices.map(() => ({centers: [], midpoints: []}));
    const children = [];
    faces.forEach((face, f) => {
      const ids = face.map((i,k) => {
        const j = face[(k+1) % face.length];
        const key = i < j ? i+','+j : j+','+i;
        if (!edges.has(key)) {
          const mid = mean([vertices[i],vertices[j]]);
          adjacent[i].midpoints.push(mid);
          adjacent[j].midpoints.push(mid);
          edges.set(key, {id: vertices.length + centers.length + edges.size, points: [vertices[i],vertices[j]]});
        }
        const edge = edges.get(key);
        edge.points.push(centers[f]);
        adjacent[i].centers.push(centers[f]);
        return edge.id;
      });
      face.forEach((i,k) => children.push([i, ids[k], vertices.length+f, ids.at(k-1)]));
    });
    const moved = vertices.map((p,i) => {
      const ring = adjacent[i], n = ring.midpoints.length;
      const F = mean(ring.centers), R = mean(ring.midpoints);
      return p.map((v,k) => (F[k] + 2*R[k] + (n-3)*v) / n);
    });
    return {vertices: moved.concat(centers, [...edges.values()].map(e => mean(e.points))), faces: children};
  }

  function subdivision(level) {
    let mesh = cube;
    for (let i=0; i<level; i++) mesh = subdivide(mesh);
    const tint = [154,217,255];
    const cage = cube.faces.map(face =>
      `<polygon points="${face.map(i => project(cube.vertices[i],244,33)).join(' ')}"/>`).join('');
    return solid(cube, 80, 33, tint, 1.25, true) + arrow +
      `<g fill="none" stroke="${guide}" stroke-width=".75" stroke-dasharray="3 4" opacity=".62">${cage}</g>` +
      solid(mesh, 244, 33, tint, [1.25,1,0.8,0.52][level]) +
      label(80,129,'控制笼 · 6 四边面') + label(244,129,`第 ${level} 级 · ${mesh.faces.length} 四边面`);
  }

  // Quadratic clamped NURBS with knots [0,0,0,1,1,1] and weights [1,w,1].
  function arc(w) {
    const exact = w === Math.SQRT1_2;
    const points = Array.from({length: 81}, (_,i) => {
      const t = i/80, a = (1-t)**2, b = 2*w*t*(1-t), c = t*t;
      return [round(33 + 98*(b+c)/(a+b+c)), round(118 - 98*(a+b)/(a+b+c))];
    });
    const curve = exact ? 'M33 20A98 98 0 0 1 131 118' : 'M' + points.join(' ');
    const position = exact ? '与圆弧重合' : w < Math.SQRT1_2 ? '在圆弧内侧' : '在圆弧外侧';
    return `<path d="M33 20V118H131" stroke="#acb0b1" fill="none"/>
      <path d="M33 20H131V118" stroke="${guide}" stroke-dasharray="3 3" fill="none"/>
      <path d="${curve}L33 118Z" fill="#83e2cb" opacity=".35"/>
      <path d="${curve}" stroke="#146150" stroke-width="3" fill="none"/>
      <path d="M33 20A98 98 0 0 1 131 118" fill="none" stroke="${ink}" stroke-width="1.5" stroke-dasharray="4 3"/>
      <path d="M174 26h23" stroke="#146150" stroke-width="3"/>
      <path d="M174 52h23" stroke="${ink}" stroke-width="1.5" stroke-dasharray="4 3"/>
      <path d="M174 71h133" stroke="#ced1cd"/>` +
      label(15,24,'P₀') + label(147,24,'P₁') + label(147,122,'P₂') +
      dot([33,20]) + dot([131,20],4) + dot([131,118]) +
      label(205,31,'二次有理曲线','start') + label(205,57,'四分之一圆','start') +
      label(174,94,'端点权重均为 1','start') + label(174,119,position,'start');
  }

  const modes = {
    poly: ['环段数', 3, 40, 1, 8, cylinder],
    subd: ['细分级别', 0, 3, 1, 2, subdivision],
    nurbs: ['P₁ 权重', 0.1, 2, 'any', 1, arc]
  };
  window.createGeometryLab = function (id) {
    const mode = modes[id];
    if (!Array.isArray(mode)) throw new RangeError('Unknown geometry lab');
    const [name, min, max, step, initial, draw] = mode;
    const lab = document.createElement('div');
    lab.className = 'geo-lab';
    lab.style.cssText = 'background:#f7f7f1;color:#202631;border:1px solid #d4d6d0;border-radius:10px;padding:8px 10px 0;font:13px/1.4 Arial,"Microsoft YaHei",sans-serif';
    lab.innerHTML = `
      <svg role="img" viewBox="0 0 324 138" style="display:block;width:100%;height:142px"></svg>
      <div style="display:flex;align-items:center;gap:8px;border-top:1px solid #dedfd9;margin-top:4px;padding:5px 0">
        <span style="font-weight:bold;white-space:nowrap">${name}<br><output></output></span>
        <input type="range" aria-label="${name}" min="${min}" max="${max}" step="${step}" value="${initial}"
          style="flex:1;min-width:0;width:100%;height:44px;margin:0;accent-color:#202631;cursor:pointer">
      </div>`;
    const svg = lab.querySelector('svg');
    const input = lab.querySelector('input');
    const output = lab.querySelector('output');
    function render() {
      const raw = input.valueAsNumber;
      const v = Math.abs(raw - Math.SQRT1_2) < 1e-12 ? Math.SQRT1_2 : raw;
      const value = id !== 'nurbs' ? String(v) : v === Math.SQRT1_2 ? '1/√2' : v.toFixed(3);
      output.textContent = value;
      input.setAttribute('aria-valuetext', value);
      svg.innerHTML = draw(v);
      svg.setAttribute('aria-label', Array.from(svg.querySelectorAll('text'), t => t.textContent).join('，'));
    }
    if (id === 'nurbs') {
      const button = document.createElement('button');
      button.type = 'button';
      button.textContent = '精确圆弧';
      button.setAttribute('aria-label', '设中间权重为 1/√2，得到精确四分之一圆');
      button.style.cssText = 'flex:none;border:1px solid #34675d;border-radius:6px;background:#d7f7eb;color:#154239;padding:0 8px;height:44px;font:inherit;cursor:pointer';
      button.addEventListener('click', () => {
        input.value = String(Math.SQRT1_2);
        render();
      });
      input.parentNode.append(button);
    }
    input.addEventListener('input', render);
    render();
    return lab;
  };
})();
