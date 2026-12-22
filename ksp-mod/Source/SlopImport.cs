// SlopForge import: reads an OBJ or STL and turns each mesh in it into the vertices and faces of one mesh armour part.
// Pure maths with no KSP state, so it can run on a background thread and be unit tested.

using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;
using BDArmoryProcPanels;
using UnityEngine;

namespace SlopForge
{
    public class ImportedMesh
    {
        public string name;
        public List<Vector3> verts = new List<Vector3>();
        public List<List<int>> faces = new List<List<int>>();
    }

    public static class SlopImport
    {
        // Loads a file and centres the whole model on the origin. Nothing is simplified: a mesh with more than
        // maxVerts vertices is split into several, each within the limit.
        public static List<ImportedMesh> Load(string path, int maxVerts)
        {
            List<ImportedMesh> meshes = path.EndsWith(".stl", StringComparison.OrdinalIgnoreCase) ? LoadStl(path) : LoadObj(path);
            Vector3 lo, hi;
            if (!Bounds(meshes, out lo, out hi)) throw new Exception("no faces found in the file");
            Vector3 mid = (lo + hi) * 0.5f;
            float weld = Mathf.Max((hi - lo).magnitude * 1e-6f, 1e-9f);
            List<ImportedMesh> result = new List<ImportedMesh>();
            foreach (ImportedMesh m in meshes)
            {
                for (int k = 0; k < m.verts.Count; k++) m.verts[k] = m.verts[k] - mid;
                Weld(m.verts, m.faces, weld);
                if (m.faces.Count > 0) result.AddRange(Split(m, maxVerts));
            }
            if (result.Count == 0) throw new Exception("no usable faces found in the file");
            return result;
        }

        public static bool Bounds(List<ImportedMesh> meshes, out Vector3 lo, out Vector3 hi)
        {
            lo = Vector3.zero; hi = Vector3.zero;
            bool any = false;
            foreach (ImportedMesh m in meshes)
                foreach (Vector3 v in m.verts)
                {
                    if (!any) { lo = v; hi = v; any = true; continue; }
                    lo = new Vector3(Mathf.Min(lo.x, v.x), Mathf.Min(lo.y, v.y), Mathf.Min(lo.z, v.z));
                    hi = new Vector3(Mathf.Max(hi.x, v.x), Mathf.Max(hi.y, v.y), Mathf.Max(hi.z, v.z));
                }
            return any;
        }

        // ---------- OBJ ----------
        // Every object ("o" line) is a mesh. Files with no objects are split by group ("g") instead.
        static List<ImportedMesh> LoadObj(string path)
        {
            string stem = Path.GetFileNameWithoutExtension(path);
            List<Vector3> all = new List<Vector3>();
            List<string> objNames = new List<string>(), grpNames = new List<string>();
            Dictionary<string, List<List<int>>> byObj = new Dictionary<string, List<List<int>>>(), byGrp = new Dictionary<string, List<List<int>>>();
            bool hasObjects = false;
            string obj = stem, grp = stem;
            char[] ws = { ' ', '\t' };
            string pending = "";
            foreach (string raw in File.ReadLines(path))
            {
                string line = pending + raw.TrimEnd();
                if (line.EndsWith("\\", StringComparison.Ordinal)) { pending = line.Substring(0, line.Length - 1) + " "; continue; }
                pending = "";
                int hash = line.IndexOf('#');
                if (hash >= 0) line = line.Substring(0, hash);
                string[] t = line.Split(ws, StringSplitOptions.RemoveEmptyEntries);
                if (t.Length == 0) continue;
                if (t[0] == "v" && t.Length >= 4) all.Add(new Vector3(F(t[1]), F(t[2]), F(t[3])));
                else if (t[0] == "f")
                {
                    List<int> f = new List<int>();
                    for (int i = 1; i < t.Length; i++)
                    {
                        int slash = t[i].IndexOf('/');
                        int k = int.Parse(slash >= 0 ? t[i].Substring(0, slash) : t[i], CultureInfo.InvariantCulture);
                        k = k > 0 ? k - 1 : all.Count + k; // negative numbers count back from the latest vertex
                        if (k < 0 || k >= all.Count) throw new Exception("a face uses vertex " + t[i] + ", which doesn't exist");
                        f.Add(k);
                    }
                    AddTo(byObj, objNames, obj, f);
                    AddTo(byGrp, grpNames, grp, f);
                }
                else if (t[0] == "o") { hasObjects = true; obj = t.Length > 1 ? string.Join(" ", t, 1, t.Length - 1) : stem; }
                else if (t[0] == "g") grp = t.Length > 1 ? string.Join(" ", t, 1, t.Length - 1) : stem;
            }
            List<ImportedMesh> result = new List<ImportedMesh>();
            foreach (string name in hasObjects ? objNames : grpNames)
            {
                ImportedMesh m = new ImportedMesh { name = name };
                Dictionary<int, int> map = new Dictionary<int, int>();
                foreach (List<int> f in (hasObjects ? byObj : byGrp)[name])
                {
                    List<int> g = new List<int>(f.Count);
                    foreach (int k in f)
                    {
                        int n;
                        if (!map.TryGetValue(k, out n)) { n = m.verts.Count; map[k] = n; m.verts.Add(all[k]); }
                        g.Add(n);
                    }
                    m.faces.Add(g);
                }
                result.Add(m);
            }
            return result;
        }

        static void AddTo(Dictionary<string, List<List<int>>> d, List<string> order, string name, List<int> f)
        {
            List<List<int>> l;
            if (!d.TryGetValue(name, out l)) { l = new List<List<int>>(); d[name] = l; order.Add(name); }
            l.Add(f);
        }

        static float F(string s) { return float.Parse(s, NumberStyles.Float, CultureInfo.InvariantCulture); }

        // ---------- STL ----------
        // A binary STL is one mesh; a text STL has one per "solid".
        static List<ImportedMesh> LoadStl(string path)
        {
            byte[] b = File.ReadAllBytes(path);
            string stem = Path.GetFileNameWithoutExtension(path);
            List<ImportedMesh> result = new List<ImportedMesh>();
            // the size gives a binary file away; its header may still start with "solid"
            if (b.Length >= 84 && 84L + 50L * BitConverter.ToUInt32(b, 80) == b.Length)
            {
                ImportedMesh m = new ImportedMesh { name = stem };
                for (int p = 84; p + 50 <= b.Length; p += 50)
                {
                    for (int k = 0; k < 3; k++)
                        m.verts.Add(new Vector3(BitConverter.ToSingle(b, p + 12 + k * 12), BitConverter.ToSingle(b, p + 16 + k * 12), BitConverter.ToSingle(b, p + 20 + k * 12)));
                    int n = m.verts.Count;
                    m.faces.Add(new List<int> { n - 3, n - 2, n - 1 });
                }
                result.Add(m);
                return result;
            }
            ImportedMesh cur = null;
            foreach (string line in Encoding.UTF8.GetString(b).Split('\n'))
            {
                string[] t = line.Split(new[] { ' ', '\t', '\r' }, StringSplitOptions.RemoveEmptyEntries);
                if (t.Length == 0) continue;
                if (t[0] == "solid") { cur = new ImportedMesh { name = t.Length > 1 ? string.Join(" ", t, 1, t.Length - 1) : stem }; result.Add(cur); }
                else if (t[0] == "vertex" && t.Length >= 4 && cur != null)
                {
                    cur.verts.Add(new Vector3(F(t[1]), F(t[2]), F(t[3])));
                    int n = cur.verts.Count;
                    if (n % 3 == 0) cur.faces.Add(new List<int> { n - 3, n - 2, n - 1 });
                }
            }
            return result;
        }

        // ---------- clean-up ----------
        struct Cell : IEquatable<Cell>
        {
            public long x, y, z;
            public bool Equals(Cell o) { return x == o.x && y == o.y && z == o.z; }
            public override bool Equals(object o) { return o is Cell && Equals((Cell)o); }
            public override int GetHashCode() { return (int)(x * 73856093L ^ y * 19349663L ^ z * 83492791L); }
        }

        // Merges vertices that share a grid cell of the given size, then drops collapsed, duplicate and
        // zero-area faces and vertices nothing uses.
        public static void Weld(List<Vector3> verts, List<List<int>> faces, float cell)
        {
            Dictionary<Cell, int> seen = new Dictionary<Cell, int>();
            int[] map = new int[verts.Count];
            List<Vector3> merged = new List<Vector3>();
            for (int i = 0; i < verts.Count; i++)
            {
                Cell c = new Cell { x = (long)Math.Round(verts[i].x / (double)cell), y = (long)Math.Round(verts[i].y / (double)cell), z = (long)Math.Round(verts[i].z / (double)cell) };
                int n;
                if (!seen.TryGetValue(c, out n)) { n = merged.Count; seen[c] = n; merged.Add(verts[i]); }
                map[i] = n;
            }
            HashSet<string> keys = new HashSet<string>();
            List<List<int>> kept = new List<List<int>>();
            int[] used = new int[merged.Count];
            for (int i = 0; i < used.Length; i++) used[i] = -1;
            List<Vector3> outVerts = new List<Vector3>();
            foreach (List<int> f in faces)
            {
                List<int> g = new List<int>(f.Count);
                foreach (int k in f) if (!g.Contains(map[k])) g.Add(map[k]);
                if (g.Count < 3) continue;
                List<Vector3> p = new List<Vector3>(g.Count);
                foreach (int k in g) p.Add(merged[k] - merged[g[0]]);
                if (MeshGeometry.FaceArea(p) <= cell * cell) continue;
                List<int> s = new List<int>(g); s.Sort();
                if (!keys.Add(string.Join(" ", s))) continue;
                for (int j = 0; j < g.Count; j++)
                {
                    if (used[g[j]] < 0) { used[g[j]] = outVerts.Count; outVerts.Add(merged[g[j]]); }
                    g[j] = used[g[j]];
                }
                kept.Add(g);
            }
            verts.Clear(); verts.AddRange(outVerts);
            faces.Clear(); faces.AddRange(kept);
        }

        // ---------- splitting ----------
        // Cuts a mesh that is over the limit into compact pieces along its faces. Every face is kept as it
        // is; vertices along a cut are repeated in the pieces on both sides.
        public static List<ImportedMesh> Split(ImportedMesh m, int maxVerts)
        {
            List<ImportedMesh> pieces = new List<ImportedMesh>();
            if (m.verts.Count <= maxVerts) { pieces.Add(m); return pieces; }
            Vector3[] centres = new Vector3[m.faces.Count];
            for (int f = 0; f < centres.Length; f++)
            {
                foreach (int k in m.faces[f]) centres[f] = centres[f] + m.verts[k];
                centres[f] = centres[f] * (1f / m.faces[f].Count);
            }
            List<int> all = new List<int>(centres.Length);
            for (int f = 0; f < centres.Length; f++) all.Add(f);
            SplitFaces(m, centres, all, maxVerts, pieces);
            for (int i = 0; i < pieces.Count; i++) pieces[i].name = m.name + " " + (i + 1) + "/" + pieces.Count;
            return pieces;
        }

        static void SplitFaces(ImportedMesh m, Vector3[] centres, List<int> faces, int maxVerts, List<ImportedMesh> pieces)
        {
            HashSet<int> used = new HashSet<int>();
            foreach (int f in faces) used.UnionWith(m.faces[f]);
            if (used.Count <= maxVerts)
            {
                ImportedMesh piece = new ImportedMesh();
                Dictionary<int, int> map = new Dictionary<int, int>();
                foreach (int f in faces)
                {
                    List<int> g = new List<int>(m.faces[f].Count);
                    foreach (int k in m.faces[f])
                    {
                        int n;
                        if (!map.TryGetValue(k, out n)) { n = piece.verts.Count; map[k] = n; piece.verts.Add(m.verts[k]); }
                        g.Add(n);
                    }
                    piece.faces.Add(g);
                }
                pieces.Add(piece);
                return;
            }
            if (faces.Count == 1) throw new Exception("'" + m.name + "' has a single face with more than " + maxVerts + " corners");

            // cut across the longest side, so that each side makes its share of the pieces
            Vector3 lo = centres[faces[0]], hi = lo;
            foreach (int f in faces)
            {
                Vector3 c = centres[f];
                lo = new Vector3(Mathf.Min(lo.x, c.x), Mathf.Min(lo.y, c.y), Mathf.Min(lo.z, c.z));
                hi = new Vector3(Mathf.Max(hi.x, c.x), Mathf.Max(hi.y, c.y), Mathf.Max(hi.z, c.z));
            }
            Vector3 d = hi - lo;
            int axis = d.x >= d.y && d.x >= d.z ? 0 : d.y >= d.z ? 1 : 2;
            List<int> sorted = new List<int>(faces);
            sorted.Sort((a, b) =>
            {
                int r = Along(centres[a], axis).CompareTo(Along(centres[b], axis));
                return r != 0 ? r : a.CompareTo(b);
            });
            int want = Mathf.Max(2, (int)Math.Ceiling(used.Count * 1.06 / maxVerts)); // 6% spare for repeated vertices
            int left = want / 2;
            int target = left == 1 ? maxVerts : (int)((long)used.Count * left / want); // a last piece is filled right up
            HashSet<int> taken = new HashSet<int>();
            int cut = 0;
            while (cut < sorted.Count - 1)
            {
                taken.UnionWith(m.faces[sorted[cut]]);
                if (taken.Count > target) break;
                cut++;
            }
            cut = Mathf.Max(cut, 1);
            SplitFaces(m, centres, sorted.GetRange(0, cut), maxVerts, pieces);
            SplitFaces(m, centres, sorted.GetRange(cut, sorted.Count - cut), maxVerts, pieces);
        }

        static float Along(Vector3 v, int axis) { return axis == 0 ? v.x : axis == 1 ? v.y : v.z; }

        public static void Triangulate(List<Vector3> verts, List<int> face, List<int> result)
        {
            if (face.Count == 3) { result.AddRange(face); return; }
            List<Vector3> p = new List<Vector3>(face.Count);
            foreach (int k in face) p.Add(verts[k]);
            Vector3 o, U, V, N;
            if (!MeshGeometry.FaceFrame(p, out o, out U, out V, out N)) return;
            float s = 0;
            foreach (Vector3 v in p) s = Mathf.Max(s, (v - o).magnitude);
            List<Vector2> flat = MeshGeometry.Project(p, o, U, V);
            for (int i = 0; i < flat.Count; i++) flat[i] = flat[i] * (1f / s); // the triangulator's tolerances expect metre-sized shapes
            List<int> idx = new List<int>(face);
            if (ModuleBDProcArmorPanel.SignedArea(flat) < 0) { flat.Reverse(); idx.Reverse(); }
            foreach (int k in ModuleBDProcArmorPanel.Triangulate(flat)) result.Add(idx[k]);
        }

        // ---------- final parts ----------
        // The mesh at its final size, relative to its own centre (which becomes the part's origin).
        public static ImportedMesh Scaled(ImportedMesh src, Vector3 scale, out Vector3 centre)
        {
            ImportedMesh m = new ImportedMesh { name = src.name };
            foreach (Vector3 v in src.verts) m.verts.Add(new Vector3(v.x * scale.x, v.y * scale.y, v.z * scale.z));
            foreach (List<int> f in src.faces) m.faces.Add(new List<int>(f));
            Vector3 lo, hi;
            Bounds(new List<ImportedMesh> { m }, out lo, out hi);
            centre = (lo + hi) * 0.5f;
            for (int i = 0; i < m.verts.Count; i++) m.verts[i] = m.verts[i] - centre;
            Weld(m.verts, m.faces, 1e-5f); // the part saves 5 decimals
            return m;
        }

        public static float Area(ImportedMesh m)
        {
            float a = 0;
            foreach (List<int> f in m.faces)
            {
                List<Vector3> p = new List<Vector3>(f.Count);
                foreach (int k in f) p.Add(m.verts[k] - m.verts[f[0]]);
                a += MeshGeometry.FaceArea(p);
            }
            return a;
        }
    }
}
