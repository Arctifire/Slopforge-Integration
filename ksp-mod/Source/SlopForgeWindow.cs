// SlopForge in the editor: pick an OBJ or STL, line up a see-through preview, and import it as mesh armour.
// Every mesh in the file becomes one BD Mesh Armor part, or several if it's over the vertex limit. Models are read from <KSP folder>/SlopForge.

using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Reflection;
using System.Threading;
using BDArmoryProcPanels;
using KSP.UI.Screens;
using UnityEngine;
using UnityEngine.Rendering;

namespace SlopForge
{
    [KSPAddon(KSPAddon.Startup.EditorAny, false)]
    public class SlopForgeWindow : MonoBehaviour
    {
        const string PartName = "BDPP.MeshArmor"; // KSP turns the underscore of the cfg name into a dot
        const string LockId = "SlopForge";
        const float MaxExtent = 32f;              // maxSize in MeshArmor.cfg

        // A number with a slider and a text box.
        class Num
        {
            public string label, text;
            public float value, min, max;
            public bool log;
            public Num(string label, float value, float min, float max, bool log = false)
            {
                this.label = label; this.min = min; this.max = max; this.log = log;
                Set(value);
            }
            public void Set(float v) { value = v; text = v.ToString("0.####", CultureInfo.InvariantCulture); }
        }

        readonly Num scale = new Num("Scale", 1f, 0.001f, 1000f, true);
        readonly Num[] turn = { new Num("Turn X", 0, -180, 180), new Num("Turn Y", 0, -180, 180), new Num("Turn Z", 0, -180, 180) };
        readonly Num[] move = { new Num("Move X", 0, -25, 25), new Num("Move Y", 0, -25, 25), new Num("Move Z", 0, -25, 25) };
        readonly Num thickness = new Num("Armour mm", 25f, 1f, 500f);
        bool flip;
        static readonly string[] HitboxModes = { "Exact", "Simple", "Flat" };
        readonly Num hitboxes = new Num("Most each", 8f, 1f, 32f);
        int hitboxMode;
        const int ManyFaces = 5000; // above this, new models start on Simple

        ApplicationLauncherButton button;
        Texture2D icon;
        bool open, locked;
        Rect rect = new Rect(320, 80, 400, 100);
        Vector2 fileScroll, meshScroll;
        string folder;
        string[] files = new string[0];
        string file;          // the loaded (or loading) one
        string status = "";
        int maxVerts = 1024;

        // loading happens on a worker thread; results are picked up in Update
        class Job { public string path; public List<ImportedMesh> meshes; public string error; public volatile bool done; }
        Job job;
        List<ImportedMesh> meshes;
        Vector3 modelSize;
        int faceCount;

        GameObject ghost;
        static Material ghostMat, wireMat;
        static readonly Color[] Tints =
        {
            new Color(0.35f, 0.75f, 1f), new Color(1f, 0.7f, 0.3f), new Color(0.5f, 1f, 0.5f), new Color(1f, 0.5f, 0.8f),
            new Color(0.8f, 0.7f, 1f), new Color(1f, 1f, 0.45f), new Color(0.4f, 1f, 0.9f), new Color(1f, 0.55f, 0.5f)
        };

        // =====================================================================
        void Start()
        {
            folder = Path.GetFullPath(Path.Combine(KSPUtil.ApplicationRootPath, "SlopForge"));
            AvailablePart info = PartLoader.getPartInfoByName(PartName);
            ModuleBDMeshArmor prefab = info != null && info.partPrefab != null ? info.partPrefab.FindModuleImplementing<ModuleBDMeshArmor>() : null;
            if (prefab != null) maxVerts = prefab.maxVerts;
            GameEvents.onGUIApplicationLauncherReady.Add(AddButton);
            GameEvents.onGUIApplicationLauncherDestroyed.Add(ForgetButton);
            if (ApplicationLauncher.Ready) AddButton();
        }

        void OnDestroy()
        {
            GameEvents.onGUIApplicationLauncherReady.Remove(AddButton);
            GameEvents.onGUIApplicationLauncherDestroyed.Remove(ForgetButton);
            if (button != null && ApplicationLauncher.Instance != null) ApplicationLauncher.Instance.RemoveModApplication(button);
            if (icon != null) Destroy(icon);
            DestroyGhost();
            EditorHandles.CursorOverWindow = false;
            SetLock(false);
        }

        void AddButton()
        {
            if (button != null || ApplicationLauncher.Instance == null) return;
            if (icon == null) icon = MakeIcon();
            button = ApplicationLauncher.Instance.AddModApplication(Open, Close, null, null, null, null,
                ApplicationLauncher.AppScenes.VAB | ApplicationLauncher.AppScenes.SPH, icon);
        }

        void ForgetButton() { button = null; }

        void Open()
        {
            open = true;
            if (Screen.width > 0) rect.x = Mathf.Clamp(rect.x, 0, Mathf.Max(0, Screen.width - rect.width));
            RefreshFiles();
            if (ghost != null) ghost.SetActive(true);
        }

        void Close()
        {
            open = false;
            if (ghost != null) ghost.SetActive(false);
            EditorHandles.CursorOverWindow = false;
            SetLock(false);
        }

        void RefreshFiles()
        {
            try
            {
                Directory.CreateDirectory(folder);
                List<string> found = new List<string>();
                foreach (string f in Directory.GetFiles(folder))
                    if (f.EndsWith(".obj", StringComparison.OrdinalIgnoreCase) || f.EndsWith(".stl", StringComparison.OrdinalIgnoreCase)) found.Add(f);
                found.Sort(StringComparer.OrdinalIgnoreCase);
                files = found.ToArray();
            }
            catch (Exception e) { files = new string[0]; status = "Can't read " + folder + ": " + e.Message; }
        }

        // =====================================================================
        void Load(string path)
        {
            DestroyGhost();
            meshes = null;
            file = path;
            status = "Loading " + Path.GetFileName(path) + "...";
            Job j = new Job { path = path };
            int limit = maxVerts;
            job = j; // an older job still running is simply ignored when it finishes
            Thread t = new Thread(() =>
            {
                try { j.meshes = SlopImport.Load(j.path, limit); }
                catch (Exception e) { j.error = e.Message; }
                j.done = true;
            });
            t.IsBackground = true;
            t.Start();
        }

        void Update()
        {
            if (job != null && job.done)
            {
                Job j = job;
                job = null;
                if (j.error != null) { status = "Couldn't load " + Path.GetFileName(j.path) + ": " + j.error; file = null; }
                else
                {
                    meshes = j.meshes;
                    Vector3 lo, hi;
                    SlopImport.Bounds(meshes, out lo, out hi);
                    modelSize = hi - lo;
                    faceCount = 0;
                    foreach (ImportedMesh m in meshes) faceCount += m.faces.Count;
                    status = "";
                    hitboxMode = faceCount > ManyFaces ? 1 : 0;
                    ResetPlacement();
                    BuildGhost();
                }
            }
            if (ghost != null && open) PlaceGhost();

            Vector2 cursor = new Vector2(Input.mousePosition.x, Screen.height - Input.mousePosition.y);
            EditorHandles.CursorOverWindow = open && rect.Contains(cursor);
            SetLock(EditorHandles.CursorOverWindow);
        }

        void SetLock(bool on)
        {
            if (on == locked) return;
            if (on) InputLockManager.SetControlLock(ControlTypes.EDITOR_LOCK | ControlTypes.EDITOR_UNDO_REDO | ControlTypes.EDITOR_GIZMO_TOOLS | ControlTypes.EDITOR_ROOT_REFLOW, LockId);
            else InputLockManager.RemoveControlLock(LockId);
            locked = on;
        }

        // Where the model's centre goes when Move is 0: on the craft's root part, or in the middle of an empty hangar.
        Vector3 Anchor()
        {
            EditorLogic e = EditorLogic.fetch;
            if (e != null && e.ship != null && e.ship.parts.Count > 0) return e.ship.parts[0].localRoot.transform.position;
            return new Vector3(0f, 10f, 0f);
        }

        void ResetPlacement()
        {
            for (int i = 0; i < 3; i++) { turn[i].Set(0); move[i].Set(0); }
        }

        Quaternion Rotation { get { return Quaternion.Euler(turn[0].value, turn[1].value, turn[2].value); } }
        Vector3 Position { get { return Anchor() + new Vector3(move[0].value, move[1].value, move[2].value); } }
        Vector3 Scale { get { return new Vector3(flip ? -scale.value : scale.value, scale.value, scale.value); } }

        // =====================================================================
        // Preview: exactly the meshes the import will use, see-through, one colour per part.
        void BuildGhost()
        {
            DestroyGhost();
            if (ghostMat == null) ghostMat = GhostMaterial(CompareFunction.LessEqual, 3500);
            if (wireMat == null) wireMat = GhostMaterial(CompareFunction.LessEqual, 3501);
            ghost = new GameObject("SlopForge_Ghost");
            float ext = Mathf.Max(modelSize.magnitude, 1e-9f);
            Vector3 light = new Vector3(0.4f, 0.8f, 0.45f).normalized;
            for (int i = 0; i < meshes.Count; i++)
            {
                ImportedMesh src = meshes[i];
                Color tint = Tints[i % Tints.Length];
                List<Vector3> v = new List<Vector3>();
                List<Color> c = new List<Color>();
                List<int> t = new List<int>(), tri = new List<int>(), wire = new List<int>();
                foreach (List<int> f in src.faces) SlopImport.Triangulate(src.verts, f, tri);
                for (int k = 0; k + 2 < tri.Count; k += 3)
                {
                    Vector3 a = src.verts[tri[k]] / ext, b = src.verts[tri[k + 1]] / ext, d = src.verts[tri[k + 2]] / ext;
                    // the shader is unlit, so shade each face by hand; both sides look the same
                    float shade = 0.45f + 0.55f * Mathf.Abs(Vector3.Dot(Vector3.Cross((b - a) * 1000f, (d - a) * 1000f).normalized, light));
                    Color col = new Color(tint.r * shade, tint.g * shade, tint.b * shade, 0.4f);
                    v.Add(a); v.Add(b); v.Add(d);
                    c.Add(col); c.Add(col); c.Add(col);
                    t.Add(v.Count - 3); t.Add(v.Count - 2); t.Add(v.Count - 1);
                }
                AddGhostPart("solid", v, c, t, MeshTopology.Triangles, ghostMat);

                List<Vector3> wv = new List<Vector3>(src.verts.Count);
                List<Color> wc = new List<Color>(src.verts.Count);
                foreach (Vector3 p in src.verts) { wv.Add(p / ext); wc.Add(new Color(tint.r, tint.g, tint.b, 0.35f)); }
                HashSet<long> seen = new HashSet<long>();
                foreach (List<int> f in src.faces)
                    for (int k = 0; k < f.Count; k++)
                    {
                        int a = f[k], b = f[(k + 1) % f.Count];
                        if (seen.Add(a < b ? ((long)a << 32) | (uint)b : ((long)b << 32) | (uint)a)) { wire.Add(a); wire.Add(b); }
                    }
                AddGhostPart("wire", wv, wc, wire, MeshTopology.Lines, wireMat);
            }
            ghost.SetActive(open);
            PlaceGhost();
        }

        void AddGhostPart(string name, List<Vector3> v, List<Color> c, List<int> idx, MeshTopology topology, Material mat)
        {
            GameObject g = new GameObject(name);
            g.transform.SetParent(ghost.transform, false);
            Mesh m = new Mesh();
            m.indexFormat = IndexFormat.UInt32;
            m.SetVertices(v);
            m.SetColors(c);
            m.SetIndices(idx.ToArray(), topology, 0);
            m.RecalculateBounds();
            g.AddComponent<MeshFilter>().sharedMesh = m;
            MeshRenderer r = g.AddComponent<MeshRenderer>();
            r.sharedMaterial = mat;
            r.shadowCastingMode = ShadowCastingMode.Off;
            r.receiveShadows = false;
        }

        static Material GhostMaterial(CompareFunction depth, int queue)
        {
            Material m = OverlayMaterial.Make(Color.white);
            if (m == null) return null;
            m.SetInt("_ZTest", (int)depth);
            m.renderQueue = queue;
            return m;
        }

        void PlaceGhost()
        {
            float ext = Mathf.Max(modelSize.magnitude, 1e-9f);
            ghost.transform.position = Position;
            ghost.transform.rotation = Rotation;
            ghost.transform.localScale = Scale * ext;
        }

        void DestroyGhost()
        {
            if (ghost == null) return;
            foreach (MeshFilter f in ghost.GetComponentsInChildren<MeshFilter>(true)) Destroy(f.sharedMesh);
            Destroy(ghost);
            ghost = null;
        }

        // =====================================================================
        // Import: write the parts into a copy of the craft and load that the way KSP's own redo does, so
        // Ctrl+Z takes the import back out again.
        void Import()
        {
            EditorLogic editor = EditorLogic.fetch;
            if (editor == null || editor.ship == null || meshes == null) return;
            if (EditorLogic.SelectedPart != null) { status = "Put down the part you're holding first."; return; }
            if (PartLoader.getPartInfoByName(PartName) == null) { status = "The BD Mesh Armor part isn't loaded. Is BDArmory installed?"; return; }
            MethodInfo restore = typeof(EditorLogic).GetMethod("RestoreState", BindingFlags.Instance | BindingFlags.NonPublic, null, new[] { typeof(int) }, null);
            FieldInfo level = typeof(EditorLogic).GetField("undoLevel", BindingFlags.Instance | BindingFlags.NonPublic);
            if (restore == null || level == null) { status = "This KSP version isn't supported."; return; }

            try
            {
                Vector3 position = Position;
                Quaternion rotation = Rotation;
                bool empty = editor.ship.parts.Count == 0;
                if (!empty) editor.SetBackup(); // so undo returns to exactly this craft, mesh edits included
                ConfigNode craft = editor.ship.SaveShip();
                int added = AddParts(craft, empty ? null : editor.ship.parts[0].localRoot, position, rotation);

                int now = (int)level.GetValue(editor);
                if (now < ShipConstruction.backups.Count) ShipConstruction.backups.RemoveRange(now, ShipConstruction.backups.Count - now);
                ShipConstruction.backups.Add(craft);
                // KSP only makes the crew manifest when the first part is placed by hand. Without one RestoreState
                // throws halfway and leaves the editor locked: no camera, no exit.
                if (empty) ShipConstruction.ShipManifest = new VesselCrewManifest();
                try { restore.Invoke(editor, new object[] { 1 }); }
                catch (TargetInvocationException e) { throw e.InnerException ?? e; }

                if (ghost != null) ghost.SetActive(false);
                ScreenMessages.PostScreenMessage("SlopForge: imported " + added + (added == 1 ? " part" : " parts"), 3f, ScreenMessageStyle.UPPER_CENTER);
                if (button != null) button.SetFalse(true); else Close();
            }
            catch (Exception e)
            {
                Debug.LogException(e);
                status = "Import failed: " + e.Message;
            }
        }

        int AddParts(ConfigNode craft, Part root, Vector3 position, Quaternion rotation)
        {
            HashSet<uint> ids = new HashSet<uint>();
            ConfigNode rootNode = null;
            string rootId = root != null ? root.partInfo.name + "_" + root.craftID : null;
            foreach (ConfigNode p in craft.GetNodes("PART"))
            {
                string id = p.GetValue("part");
                uint n;
                if (uint.TryParse(id.Substring(id.LastIndexOf('_') + 1), out n)) ids.Add(n);
                if (id == rootId) rootNode = p;
            }
            if (root != null && rootNode == null) throw new Exception("couldn't find the craft's root part");

            // biggest first: it attaches to the craft (or is the root), and the rest attach to it so they move together
            List<KeyValuePair<float, ImportedMesh>> order = new List<KeyValuePair<float, ImportedMesh>>();
            Dictionary<ImportedMesh, Vector3> centres = new Dictionary<ImportedMesh, Vector3>();
            foreach (ImportedMesh src in meshes)
            {
                Vector3 centre;
                ImportedMesh m = SlopImport.Scaled(src, Scale, out centre);
                if (m.faces.Count == 0) continue; // vanishes at this scale
                centres[m] = centre;
                order.Add(new KeyValuePair<float, ImportedMesh>(SlopImport.Area(m), m));
            }
            if (order.Count == 0) throw new Exception("the model is too small at this scale");
            order.Sort((a, b) => b.Key.CompareTo(a.Key));

            uint next = 4293024571;
            ConfigNode parentNode = rootNode;
            string parentId = rootId;
            Vector3 parentPos = root != null ? root.transform.position : Vector3.zero;
            Quaternion parentRot = root != null ? root.transform.rotation : Quaternion.identity;
            for (int i = 0; i < order.Count; i++)
            {
                while (!ids.Add(next)) next++;
                string id = PartName + "_" + next;
                Vector3 pos = position + rotation * centres[order[i].Value];
                ConfigNode node = PartNode(order[i].Value, id, pos, rotation, parentId, parentPos, parentRot);
                craft.AddNode(node);
                if (parentNode != null) parentNode.AddValue("link", id);
                if (i == 0) { parentNode = node; parentId = id; parentPos = pos; parentRot = rotation; }
            }
            return order.Count;
        }

        ConfigNode PartNode(ImportedMesh m, string id, Vector3 pos, Quaternion rot, string parentId, Vector3 parentPos, Quaternion parentRot)
        {
            bool isRoot = parentId == null;
            Quaternion back = Quaternion.Inverse(parentRot);
            ConfigNode n = new ConfigNode("PART");
            n.AddValue("part", id);
            n.AddValue("partName", "Part");
            n.AddValue("persistentId", FlightGlobals.GetUniquepersistentId());
            n.AddValue("pos", KSPUtil.WriteVector(pos));
            n.AddValue("attPos", "0,0,0");
            n.AddValue("attPos0", KSPUtil.WriteVector(isRoot ? pos : back * (pos - parentPos)));
            n.AddValue("rot", KSPUtil.WriteQuaternion(rot));
            n.AddValue("attRot", "0,0,0,1");
            n.AddValue("attRot0", KSPUtil.WriteQuaternion(isRoot ? rot : back * rot));
            n.AddValue("mir", "1,1,1");
            n.AddValue("symMethod", EditorDriver.editorFacility == EditorFacility.SPH ? "Mirror" : "Radial");
            n.AddValue("autostrutMode", "Off");
            n.AddValue("rigidAttachment", "False");
            n.AddValue("istg", "-1");
            n.AddValue("resPri", "0");
            n.AddValue("dstg", "0");
            n.AddValue("sidx", "-1");
            n.AddValue("sqor", "-1");
            n.AddValue("sepI", "-1");
            n.AddValue("attm", isRoot ? "0" : "1");
            n.AddValue("sameVesselCollision", "False");
            n.AddValue("modCost", "0");
            n.AddValue("modMass", "0");
            n.AddValue("modSize", "0,0,0");
            if (!isRoot) n.AddValue("srfN", "srfAttach," + parentId + ",,0|0|0,0|1|0,0|0|0");
            n.AddNode("EVENTS");
            n.AddNode("ACTIONS");
            n.AddNode("PARTDATA");

            string mm = thickness.value.ToString("0.###", CultureInfo.InvariantCulture);
            ConfigNode hp = n.AddNode("MODULE");
            hp.AddValue("name", "HitpointTracker");
            hp.AddValue("isEnabled", "True");
            hp.AddValue("Armor", mm);
            hp.AddValue("ArmorThickness", mm);
            hp.AddValue("stagingEnabled", "True");

            ConfigNode mesh = n.AddNode("MODULE");
            mesh.AddValue("name", "ModuleBDMeshArmor");
            mesh.AddValue("isEnabled", "True");
            mesh.AddValue("meshVerts", MeshGeometry.FormatVerts(m.verts));
            mesh.AddValue("meshFaces", MeshGeometry.FormatFaces(m.faces));
            mesh.AddValue("hitboxMode", HitboxModes[hitboxMode]);
            mesh.AddValue("hitboxCount", Mathf.Clamp(Mathf.Round(hitboxes.value), 1f, 32f).ToString("0", CultureInfo.InvariantCulture));
            mesh.AddValue("stagingEnabled", "True");
            return n;
        }

        // =====================================================================
        void OnGUI()
        {
            if (!open) return;
            GUI.skin = HighLogic.Skin;
            rect = GUILayout.Window(GetInstanceID(), rect, Draw, "SlopForge import", GUILayout.Width(400));
            rect.x = Mathf.Clamp(rect.x, 60 - rect.width, Screen.width - 60);
            rect.y = Mathf.Clamp(rect.y, 0, Screen.height - 40);
        }

        void Draw(int id)
        {
            GUILayout.BeginHorizontal();
            GUILayout.Label("OBJ and STL files in KSP's SlopForge folder:");
            if (GUILayout.Button("Refresh", GUILayout.Width(65))) RefreshFiles();
            if (GUILayout.Button("Open", GUILayout.Width(50))) Application.OpenURL("file:///" + folder.Replace('\\', '/'));
            GUILayout.EndHorizontal();

            fileScroll = GUILayout.BeginScrollView(fileScroll, GUILayout.Height(110));
            if (files.Length == 0) GUILayout.Label("No models yet. Press Open, copy one in, then press Refresh.");
            for (int i = 0; i < files.Length; i++)
                if (GUILayout.Toggle(files[i] == file, Path.GetFileName(files[i]), GUI.skin.button) != (files[i] == file)) Load(files[i]);
            GUILayout.EndScrollView();

            if (meshes != null)
            {
                Row(scale);
                GUILayout.Label("Size: " + Metres(modelSize.x) + " x " + Metres(modelSize.y) + " x " + Metres(modelSize.z) + " m (before turning)");
                for (int i = 0; i < 3; i++) Row(turn[i], 90f);
                for (int i = 0; i < 3; i++) Row(move[i]);
                Row(thickness);
                GUILayout.BeginHorizontal();
                GUILayout.Label("Hitboxes", GUILayout.Width(75));
                hitboxMode = GUILayout.Toolbar(hitboxMode, HitboxModes);
                GUILayout.EndHorizontal();
                if (hitboxMode == 1) Row(hitboxes);
                if (hitboxMode == 2) GUILayout.Label("One flat plate per part, without physics. The model still looks the same.");
                GUILayout.BeginHorizontal();
                flip = GUILayout.Toggle(flip, "Mirror left/right");
                if (GUILayout.Button("Reset position", GUILayout.Width(120))) ResetPlacement();
                GUILayout.EndHorizontal();

                meshScroll = GUILayout.BeginScrollView(meshScroll, GUILayout.Height(90));
                foreach (ImportedMesh m in meshes)
                {
                    GUILayout.Label(m.name + ": " + m.verts.Count + " vertices");
                }
                GUILayout.EndScrollView();
                bool tooBig = Mathf.Max(modelSize.x, Mathf.Max(modelSize.y, modelSize.z)) * scale.value > MaxExtent * 2f;
                if (tooBig) GUILayout.Label("Over 64 m: vertices more than 32 m from a part's centre get pulled in if you edit them.");
                if (hitboxMode == 0 && faceCount > ManyFaces) GUILayout.Label(faceCount + " faces. With Exact, curved ones each need their own hitbox, and launching can hang the game.");
                if (GUILayout.Button("Import " + meshes.Count + (meshes.Count == 1 ? " part" : " parts"), GUILayout.Height(30))) Import();
            }
            if (status.Length > 0) GUILayout.Label(status);
            GUI.DragWindow();
        }

        string Metres(float v) { return (v * scale.value).ToString("0.##", CultureInfo.InvariantCulture); }

        void Row(Num n, float step = 0f)
        {
            GUILayout.BeginHorizontal();
            GUILayout.Label(n.label, GUILayout.Width(75));
            float before = n.log ? Mathf.Log10(Mathf.Clamp(n.value, n.min, n.max)) : Mathf.Clamp(n.value, n.min, n.max);
            float after = n.log
                ? GUILayout.HorizontalSlider(before, Mathf.Log10(n.min), Mathf.Log10(n.max))
                : GUILayout.HorizontalSlider(before, n.min, n.max);
            if (Mathf.Abs(after - before) > 1e-5f)
            {
                float v = n.log ? Mathf.Pow(10f, after) : after;
                // two or three significant digits while sliding; type for anything finer
                n.Set(n.log ? float.Parse(v.ToString("G2", CultureInfo.InvariantCulture), NumberStyles.Float, CultureInfo.InvariantCulture) : Mathf.Round(v * 10f) / 10f);
            }
            if (step > 0 && GUILayout.Button("+" + step.ToString("0", CultureInfo.InvariantCulture), GUILayout.Width(40)))
                n.Set(Mathf.Repeat(n.value + step + 180f, 360f) - 180f);
            string text = GUILayout.TextField(n.text, GUILayout.Width(70));
            if (text != n.text)
            {
                n.text = text;
                float v;
                if (float.TryParse(text.Replace(',', '.'), NumberStyles.Float, CultureInfo.InvariantCulture, out v)
                    && !float.IsNaN(v) && !float.IsInfinity(v) && (n != scale && n != thickness || v > 0f)) n.value = v;
            }
            GUILayout.EndHorizontal();
        }

        // A faceted "S" plate: drawn here so the mod needs no texture file.
        static Texture2D MakeIcon()
        {
            const int N = 38;
            string[] art = { ".#####.", "##...##", "##.....", ".#####.", ".....##", "##...##", ".#####." };
            Texture2D t = new Texture2D(N, N, TextureFormat.ARGB32, false);
            for (int y = 0; y < N; y++)
                for (int x = 0; x < N; x++)
                {
                    int cx = (x - 5) / 4, cy = (N - 1 - y - 5) / 4;
                    bool on = x >= 5 && N - 1 - y >= 5 && cx < 7 && cy < 7 && art[cy][cx] == '#';
                    t.SetPixel(x, y, on ? (x + y > N ? new Color(0.45f, 0.8f, 1f) : new Color(0.3f, 0.6f, 0.85f)) : new Color(0, 0, 0, 0));
                }
            t.Apply();
            return t;
        }
    }
}
