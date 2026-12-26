// Small diagrams for the eight branches of the map.
(() => {
  const art = {
    start: '<path d="M5 39 12 11l23-5 9 9-6 30-24 4z" fill="#fff9"/><path d="m12 11 24 3 8 1m-8-1-2-8M15 20l12-2M14 25l8-1M12 30l7-1"/><path fill="var(--tone)" d="m20 38 3-8L42 10l6 6-20 20z"/><path d="m24 30 5 5M39 13l6 6M20 38l3-1-2-2z" fill="currentColor"/>',
    shape: '<path fill="#fff9" d="M19 33 11 29 9 16l7-9 12-3 11 5 4 12-4 3-1 7-6 3-1 6 13 6-27 3-9-7 10-4z"/><path d="m11 29 10-4 1-12-6-6m6 6 9-1 8-3m-8 3 3 8 9 1m-22 4 13-5-2 14-11-9-2 8m12 7-12-7m-1 5 8 6 5-4M9 16l13-3M26 44l-1 4m-4-24 11 4 6-1M28 4l3 8"/>',
    finish: '<path fill="#fffa" d="m6 17 19-11 20 11v20L26 48 6 37z"/><path fill="var(--tone)" d="m6 17 20 11v20L6 37z"/><path d="M25 6v22m-19-11 20 11 19-11M16 12l20 10v20M16 42V22l19-11M6 27l20 11 19-11M26 28v20"/><path d="m6 17 10 5v10L6 27zm10 15 10 6v10l-10-6zm10-4 10-6v10l-10 6zM16 12l10-6 10 5-10 6z" fill="#202325"/>',
    controls: '<path d="M7 11 15 6l17 25-6 4ZM26 35l4-7 14-16 3 4Z" fill="#fffd"/><path d="M7 37q16 14 35 5m-3-5 5 5-4 6M10 23v9m-4-4h8"/><g fill="var(--tone)"><circle cx="11" cy="10" r="6"/><circle cx="29" cy="31" r="5"/><rect x="38" y="8" width="12" height="12" rx="2"/></g>',
    posing: '<path d="M8 12Q26 2 44 12v12q0 15-18 23Q8 39 8 24Z" fill="#fffd"/><path d="M12 18q6-5 10-2m8 0q4-3 10 2M12 23q4 4 10 0m8 0q5 4 10 0M17 32q9 9 18 0"/><g fill="var(--tone)"><circle cx="12" cy="18" r="3"/><circle cx="40" cy="18" r="3"/><circle cx="17" cy="32" r="3"/><circle cx="35" cy="32" r="3"/></g>',
    motion: '<path fill="#fffc" d="m10 10 12 1 16 15-6 6-21-11zM35 31l5-2 4 15-7 1z"/><circle cx="12" cy="12" r="6" fill="var(--tone)"/><circle cx="36" cy="29" r="5" fill="var(--tone)"/><circle cx="41" cy="45" r="3" fill="#fff"/><path d="M7 27a24 24 0 0 0 20 17m-5-5 6 5-6 4M31 7q13 2 16 14" stroke-dasharray="4 3"/>',
    basics: '<path d="m26 32-18 9m18-9 18 10M26 32V5" stroke-width="2.4"/><path d="m21 11 5-6 5 6M9 34l-2 8 8 1m29-8 1 8-8 1"/><path fill="#fff9" d="m10 19 16-8 16 8-16 9z"/><path d="m10 19 16 9v12L10 31z" fill="var(--tone)"/><path d="M26 40l16-9V19M26 11v13" stroke-dasharray="2 3"/><circle cx="26" cy="28" r="3" fill="#fff"/>',
    poly: '<path fill="#fff9" d="M5 19 19 6l20 4 8 17-14 18-20-4z"/><path fill="var(--tone)" d="m5 19 21 6 7 20-20-4z"/><path d="m5 19 21 6 13-15M19 6l7 19 21 2m-21-2-13 16m13-16 7 20M5 19l14-13 20 4 8 17-14 18-20-4z"/><g fill="white">'+[[5,19],[19,6],[39,10],[47,27],[33,45],[13,41],[26,25]].map(([x,y]) => '<circle cx="'+x+'" cy="'+y+'" r="2.2"/>').join('')+'</g>',
    subd: '<path d="M8 13Q13 5 25 5t18 8c5 7 5 21 0 27-8 10-26 10-35 0-5-6-5-21 0-27Z" fill="#fff9"/><path fill="var(--tone)" d="M8 13q18 13 35 0-12 7-8 33-10 3-20-1 4-24-7-32Z"/><path d="M15 45Q20 22 8 13m27 33q-4-24 8-33M5 24q21 14 41 0M6 35q20 14 40 0M8 13q18 13 35 0M15 7q14 8 23 2M17 17q8-11 16-11m3 11Q28 6 18 6M25 20q3 15 0 27"/>',
    nurbs: '<path fill="#fff9" d="M4 28C25 43 26 0 44 9l5 19C31 17 27 61 8 47Z"/><path d="M5 34C25 48 26 5 46 15M6 40C25 54 26 11 47 21M15 31l4 19m7-28 5 19M36 10l5 17M4 28l10-15 22-9 8 5" stroke-width="1.3"/><g fill="var(--tone)"><path d="M2 26h5v5H2zM12 11h5v5h-5zM34 2h5v5h-5zM42 7h5v5h-5z"/></g>'
  };
  window.branchIcon = id => '<svg class="diagram" viewBox="0 0 52 52" aria-hidden="true" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.65">'+art[id]+'</svg>';

  // Project a torus knot into an SVG engraving. The depth order keeps the crossings legible.
  function engraving() {
    const tau = Math.PI * 2, rings = 84, sides = 14;
    function point(t) {
      const r = 2.15 + Math.cos(t*3);
      return [r*Math.sin(2*t), -r*Math.cos(2*t), -1.32*Math.sin(3*t)];
    }
    const unit = v => v.map(n => n/Math.hypot(...v));
    const cross = ([a,b,c],[x,y,z]) => [b*z-c*y,c*x-a*z,a*y-b*x];
    const lines = Array.from({length:rings},(_,i) => {
      const t = tau*i/rings, p = point(t);
      const u = unit(point(t+.001).map((n,j) => n-p[j]));
      const v = unit(cross(u,[0,0,1])), w = cross(u,v);
      return Array.from({length:sides},(_,k) => {
        const a = k*tau/sides;
        const normal = v.map((n,j) => Math.sin(a)*n + Math.cos(a)*w[j]);
        const [x,y,z] = p.map((n,j) => n+.76*normal[j]);
        return {xy:(100+24*x).toFixed(1)+','+(102+24*y).toFixed(1), z, light:normal[2]*.58-normal[1]*.55-normal[0]*.48};
      });
    });
    const faces = [];
    lines.forEach((row,i) => row.forEach((p,k) => {
      const next = lines[(i+1)%rings], j=(k+1)%sides;
      const corners=[p,next[k],next[j],row[j]];
      const z=corners.reduce((a,b)=>a+b.z,0);
      const light=corners.reduce((a,b)=>a+b.light,0)/4;
      const fill = light>.76 ? '#fffaa3' : light>.37 ? '#ffed39' : light>0 ? '#f5ce24' : light>-.3 ? '#c39623' : '#595129';
      faces.push({ z, mark:'<polygon points="'+corners.map(p=>p.xy).join(' ')+'" fill="'+fill+'"/>' });
    }));
    return '<svg class="knot" viewBox="0 0 200 186" aria-hidden="true"><g fill="none" stroke="#888c83" stroke-width=".8"><circle cx="100" cy="95" r="87" stroke-dasharray="2 5"/><path d="M100 0v186M4 95h192" stroke-dasharray="10 4 2 4"/><path d="M6 16h12m-6-6v12m170-6h12m-6-6v12M6 171h12m-6-6v12m170-6h12m-6-6v12"/></g><g stroke="#25251b" stroke-width=".69" stroke-linejoin="round">'+faces.sort((a,b)=>a.z-b.z).map(f=>f.mark).join('')+'</g></svg>';
  }
  window.mapEngraving = engraving();
})();
