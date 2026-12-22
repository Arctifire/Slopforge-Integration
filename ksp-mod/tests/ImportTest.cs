using System; using System.IO; using System.Collections.Generic; using UnityEngine; using BDArmoryProcPanels; using SlopForge;
static class ImportTest {
 static int bad=0; static void Check(bool ok,string what){ Console.WriteLine((ok?"ok   ":"FAIL ")+what); if(!ok) bad++; }
 static string Tmp(string ext,string text){ string p=Path.Combine(Path.GetTempPath(),"slop_"+Guid.NewGuid().ToString("N")+ext); File.WriteAllText(p,text); return p; }
 static string Cube(float x,int first){ var s=""; for(int i=0;i<8;i++){ int k=i&3; s+=$"v {x+(k==1||k==2?1:0)} {(k>=2?1:0)} {i>>2}\n"; }
  foreach(var f in new[]{"1 2 3 4","8 7 6 5","1 5 6 2","2 6 7 3","3 7 8 4","4 8 5 1"}){ s+="f"; foreach(var t in f.Split(' ')) s+=" "+(int.Parse(t)+first)+"//1"; s+="\n"; } return s; }
 static string Ball(int n,float r){ var s=new System.Text.StringBuilder(); // latitude rings
  s.Append($"v 0 {r} 0\nv 0 {-r} 0\n"); for(int i=1;i<n;i++) for(int j=0;j<2*n;j++){ double a=Math.PI*i/n,b=Math.PI*j/n; s.Append($"v {r*Math.Sin(a)*Math.Cos(b):R} {r*Math.Cos(a):R} {r*Math.Sin(a)*Math.Sin(b):R}\n"); }
  Func<int,int,int> id=(i,j)=>3+(i-1)*2*n+j%(2*n); for(int j=0;j<2*n;j++){ s.Append($"f 1 {id(1,j+1)} {id(1,j)}\nf 2 {id(n-1,j)} {id(n-1,j+1)}\n"); for(int i=1;i<n-1;i++) s.Append($"f {id(i,j)} {id(i,j+1)} {id(i+1,j+1)} {id(i+1,j)}\n"); } return s.ToString(); }
 static int OpenEdges(ImportedMesh m){ var d=new Dictionary<string,int>(); foreach(var f in m.faces) for(int i=0;i<f.Count;i++){ int a=f[i],b=f[(i+1)%f.Count]; string k=Math.Min(a,b)+"_"+Math.Max(a,b); int n; d.TryGetValue(k,out n); d[k]=n+1; } int o=0; foreach(var v in d.Values) if(v!=2) o++; return o; }
 static void Main(){
  System.Threading.Thread.CurrentThread.CurrentCulture=System.Globalization.CultureInfo.InvariantCulture;
  var one=SlopImport.Load(Tmp(".obj",Cube(0,0)),1024); Check(one.Count==1&&one[0].verts.Count==8&&one[0].faces.Count==6&&one[0].faces[0].Count==4,"cube: one mesh, quads kept");
  var two=SlopImport.Load(Tmp(".obj","o Hull\n"+Cube(0,0)+"o Turret top\n"+Cube(5,8)),1024); Check(two.Count==2&&two[1].name=="Turret top","each object is its own mesh");
  Vector3 c0,c1; SlopImport.Scaled(two[0],Vector3.one,out c0); var s1=SlopImport.Scaled(two[1],new Vector3(2,2,2),out c1); Check(Math.Abs(c0.x+2.5f)<1e-4&&Math.Abs(c1.x-5f)<1e-4&&Math.Abs(SlopImport.Area(s1)-24)<1e-3,"positions and scale");
  SlopImport.Scaled(two[1],new Vector3(-1,1,1),out c1); Check(Math.Abs(c1.x+2.5f)<1e-4,"mirroring");
  Check(SlopImport.Load(Tmp(".obj","g a\n"+Cube(0,0)+"g b\n"+Cube(5,8)),1024).Count==2,"groups split when there are no objects");
  Check(SlopImport.Load(Tmp(".obj","o x\ng a\n"+Cube(0,0)+"g b\n"+Cube(5,8)),1024).Count==1,"objects win over groups");
  Check(SlopImport.Load(Tmp(".obj","v 0 0 0\nv 1 0 0\nv 0 1 0\nf -3 -2 \\\n-1\n"),1024)[0].faces.Count==1,"negative indices and line continuation");
  foreach(float r in new[]{3f,0.003f,3000f}){ var sw=System.Diagnostics.Stopwatch.StartNew(); var ps=SlopImport.Load(Tmp(".obj",Ball(80,r)),1024); double ar0=0; int nf=0,mx=0; foreach(var x in ps){ ar0+=SlopImport.Area(x); nf+=x.faces.Count; mx=Math.Max(mx,x.verts.Count);} 
   Check(mx<=1024&&nf==160*80&&ps.Count<=16&&Math.Abs(ar0/(4*Math.PI*r*r)-1)<0.001,$"ball radius {r}: 12642 verts, every face kept in {ps.Count} parts (max {mx}), {sw.ElapsedMilliseconds} ms"); }
  // open wavy sheet keeps its outline
  var g=new System.Text.StringBuilder(); int N=100; for(int i=0;i<N;i++) for(int j=0;j<N;j++) g.Append($"v {i/10.0:R} {0.3*Math.Sin(i/15.0)*Math.Cos(j/12.0):R} {j/10.0:R}\n"); for(int i=0;i<N-1;i++) for(int j=0;j<N-1;j++){ int a=i*N+j+1; g.Append($"f {a} {a+1} {a+N+1} {a+N}\n"); }
  var sh=SlopImport.Load(Tmp(".obj",g.ToString()),1024); Vector3 lo,hi; SlopImport.Bounds(sh,out lo,out hi); int sf=0,sm=0; foreach(var x in sh){sf+=x.faces.Count;sm=Math.Max(sm,x.verts.Count);} Check(sm<=1024&&sf==99*99&&Math.Abs(hi.x-lo.x-9.9f)<0.01&&Math.Abs(hi.z-lo.z-9.9f)<0.01,$"open sheet: {sh.Count} parts, all faces kept, edges stay put ({hi.x-lo.x} x {hi.z-lo.z})");
  var many=new System.Text.StringBuilder("o bits\n"); for(int i=0;i<400;i++) many.Append(Cube(i*3,i*8)); var bits=SlopImport.Load(Tmp(".obj",many.ToString()),1024); int bf=0; foreach(var x in bits) bf+=x.faces.Count; Check(bf==2400&&bits.Count<=5,$"400 loose cubes: {bits.Count} parts, all {bf} faces kept");
  string stl="solid a\n"; foreach(var q in new[]{"0 0 0|1 0 0|0 1 0","1 0 0|1 1 0|0 1 0"}){ stl+="facet normal 0 0 1\nouter loop\n"; foreach(var v in q.Split('|')) stl+="vertex "+v+"\n"; stl+="endloop\nendfacet\n"; } stl+="endsolid a\n";
  var st=SlopImport.Load(Tmp(".stl",stl),1024); Check(st.Count==1&&st[0].verts.Count==4&&st[0].faces.Count==2,"text STL welds");
  var by=new List<byte>(new byte[80]); by.AddRange(BitConverter.GetBytes(1u)); foreach(float f in new[]{0f,0,1,0,0,0,1,0,0,0,1,0}) by.AddRange(BitConverter.GetBytes(f)); by.Add(0);by.Add(0); string bp=Tmp(".stl",""); File.WriteAllBytes(bp,by.ToArray()); Check(SlopImport.Load(bp,1024)[0].verts.Count==3,"binary STL");
  bool threw=false; try{ SlopImport.Load(Tmp(".obj","v 0 0 0\n"),1024);}catch(Exception){threw=true;} Check(threw,"empty file is an error");
  // the finished mesh goes through the plate builder
  Vector3 cc; var fin=SlopImport.Scaled(SlopImport.Load(Tmp(".obj",Ball(80,3)),1024)[0],Vector3.one,out cc); var h=new List<Vector3[]>(); float ar=MeshGeometry.BuildShell(MeshGeometry.ParseVerts(MeshGeometry.FormatVerts(fin.verts)),MeshGeometry.ParseFaces(MeshGeometry.FormatFaces(fin.faces),fin.verts.Count),0.025f,1f,new MeshData(),h); int ok=0; foreach(var x in h) if(MeshGeometry.HullHasVolume(x)) ok++; Check(Math.Abs(ar/SlopImport.Area(fin)-1)<0.001&&ok==h.Count,$"plate builds from the saved text, {h.Count} colliders");
  Console.WriteLine(bad==0?"ALL PASSED":bad+" FAILED"); Environment.Exit(bad); }}
