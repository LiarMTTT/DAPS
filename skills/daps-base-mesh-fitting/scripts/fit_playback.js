/* Uniform rig samples. Rotations are XYZW. Positions and pivots must share the mesh frame.
   Each sample contains the posed position of the bind pivot, never the affine intercept. */
const FitPlayback=(()=>{
 function prepare(pivot,samples){
   if(pivot.length!==3||!pivot.every(Number.isFinite)||samples.length<4)throw Error('invalid bind pivot or sparse track');
   let previous=null;
   const keys=samples.map(sample=>{
     const a=sample.transform.slice();
     if(a.length!==7||!a.every(Number.isFinite))throw Error('bad pivot sample');
     const len=Math.hypot(a[0],a[1],a[2],a[3]);
     if(len<1e-6)throw Error('empty rotation');
     const sign=previous&&a[0]*previous[0]+a[1]*previous[1]+a[2]*previous[2]+a[3]*previous[3]<0?-1:1;
     for(let i=0;i<4;i++)a[i]*=sign/len;
     previous=a;
     return {sample,a}
   });
   // Match accelerations on the rigid path. Solve the clamped spline's triangular system
   // once per clip, using the four nearest samples for each endpoint derivative.
   const last=keys.length-1;
   const slope=(i,d)=>keys[i].a.map((x,k)=>d*(-11*x+18*keys[i+d].a[k]-9*keys[i+2*d].a[k]+2*keys[i+3*d].a[k])/6);
   keys[0].m=slope(0,1);keys[last].m=slope(last,-1);
   const f=new Float64Array(keys.length);
   for(let i=1;i<last;i++){
     f[i]=1/(4-f[i-1]);
     keys[i].m=keys[i].a.map((_,k)=>(3*(keys[i+1].a[k]-keys[i-1].a[k])-keys[i-1].m[k])*f[i])
   }
   for(let i=last-1;i>0;i--)for(let k=0;k<7;k++)keys[i].m[k]-=f[i]*keys[i+1].m[k];
   return {pivot,keys}
 }
 function hermite(count,phase){
   if(!Number.isFinite(phase)||count<4)throw Error('bad phase or track');
   const v=Math.min(1,Math.max(0,phase))*(count-1);
   const j=Math.min(count-2,Math.floor(v)),t=v-j,t2=t*t;
   const idx=Math.max(0,Math.min(count-4,j-1));
   const weights=[0,0,0,0];
   weights[j-idx]=1-t2*(3-2*t);
   weights[j-idx+1]=t2*(3-2*t);
   // Centered tangents across interior knots. Avoid duplicated endpoint samples.
   const left=t*(1-t)*(1-t),right=t2*(t-1);
   if(j===0){
     weights[0]-=left*11/6;weights[1]+=left*3;weights[2]-=left*1.5;weights[3]+=left/3
   }else{
     weights[j-idx-1]-=left*.5;weights[j-idx+1]+=left*.5
   }
   if(j===count-2){
     weights[3]+=right*11/6;weights[2]-=right*3;weights[1]+=right*1.5;weights[0]-=right/3
   }else{
     weights[j-idx]-=right*.5;weights[j-idx+2]+=right*.5
   }
   return {idx,weights,j,t}
 }
 function sample(track,phase){
   const {pivot,keys}=track,{idx,weights,j,t}=hermite(keys.length,phase);
   const v=[0,0,0,0,0,0,0],knots=[];
   for(let i=0;i<4;i++)knots.push(keys[idx+i].sample);
   const a=keys[j],b=keys[j+1],s=t*t*(3-2*t),l=t*(1-t)*(1-t),r=t*t*(t-1);
   for(let k=0;k<7;k++)v[k]=(1-s)*a.a[k]+s*b.a[k]+l*a.m[k]+r*b.m[k];
   const len=Math.hypot(v[0],v[1],v[2],v[3]);
   const x=v[0]/len,y=v[1]/len,z=v[2]/len,w=v[3]/len;
   const mat=[1-2*(y*y+z*z),2*(x*y-w*z),2*(x*z+w*y),v[4],
       2*(x*y+w*z),1-2*(x*x+z*z),2*(y*z-w*x),v[5],
       2*(x*z-w*y),2*(y*z+w*x),1-2*(x*x+y*y),v[6]];
   for(let i=0;i<12;i+=4)mat[i+3]-=mat[i]*pivot[0]+mat[i+1]*pivot[1]+mat[i+2]*pivot[2];
   return {mat,knots,coef:weights}
 }
 return {prepare,hermite,sample}
})();
if(typeof module!=='undefined'&&module.exports)module.exports=FitPlayback;
