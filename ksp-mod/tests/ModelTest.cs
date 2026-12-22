// Hitbox counts for whole models, in every hitbox mode.
// Usage: ModelTest.exe [model.obj ...]
using System; using System.Collections.Generic; using System.Linq; using UnityEngine; using BDArmoryProcPanels; using SlopForge;
static class ModelTest {
 static int bad=0; static void Check(bool ok,string what){ Console.WriteLine((ok?"ok   ":"FAIL ")+what); if(!ok) bad++; }
 static List<Vector3[]> Hulls(List<Vector3> v,List<List<int>> f,int mode,out MeshData md){ var h=new List<Vector3[]>(); md=new MeshData(); MeshGeometry.BuildShell(v,f,0.025f,1f,md,h,mode); return h; }
 static void Extent(IEnumerable<Vector3> p,out Vector3 lo,out Vector3 hi){ lo=new Vector3(1e9f,1e9f,1e9f); hi=-lo; foreach(var x in p){ lo=new Vector3(Math.Min(lo.x,x.x),Math.Min(lo.y,x.y),Math.Min(lo.z,x.z)); hi=new Vector3(Math.Max(hi.x,x.x),Math.Max(hi.y,x.y),Math.Max(hi.z,x.z)); } }
 static bool Finite(Vector3[] h){ return h.All(p=>!float.IsNaN(p.x+p.y+p.z)&&!float.IsInfinity(p.x+p.y+p.z)); }
 static void Main(string[] a){
  System.Threading.Thread.CurrentThread.CurrentCulture=System.Globalization.CultureInfo.InvariantCulture; MeshData m0,m;
  foreach(var p in a){ var ps=SlopImport.Load(p,1024); foreach(int mode in new[]{Hitboxes.Exact,16,8,4,1,Hitboxes.Flat}){ var sw=System.Diagnostics.Stopwatch.StartNew(); int n=0,mx=0,pts=0,none=0; bool fin=true; foreach(var src in ps){ Vector3 c; var s=SlopImport.Scaled(src,Vector3.one,out c); var h=Hulls(s.verts,s.faces,mode,out m); if(mode==Hitboxes.Exact) h.RemoveAll(x=>!MeshGeometry.HullHasVolume(x)); if(mode==Hitboxes.Flat) h.RemoveAll(x=>!MeshGeometry.HullHasVolume(x)); n+=h.Count; mx=Math.Max(mx,h.Count); if(h.Count==0) none++; foreach(var x in h){ pts=Math.Max(pts,x.Length); fin&=Finite(x);} }
    Console.WriteLine($"{System.IO.Path.GetFileName(p)} mode {mode}: {ps.Count} parts, {n} hitboxes, most per part {mx}, most points {pts}, parts with none {none}, {sw.ElapsedMilliseconds} ms"); Check(fin&&(mode==Hitboxes.Exact||mx<=Math.Max(1,mode))&&(mode==0||pts<=120),"limits hold"); } }
  Console.WriteLine(bad==0?"ALL PASSED":bad+" FAILED"); Environment.Exit(bad); } }
