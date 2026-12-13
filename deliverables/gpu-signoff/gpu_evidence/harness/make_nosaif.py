#!/usr/bin/env python3
"""Generate bit-exact gatesim_nosaif and gatesim_nosaif_readfirst (no SAIF tracking + hoisted buffers + identity-buffer collapse)."""
import os
from pathlib import Path
import subprocess

SOC = Path(os.environ.get("SOC_ROOT", Path(__file__).resolve().parents[4])).resolve()
SRC = SOC / "source/student-mini-v1-cpu-gpu/sources/tools/gatesim/gatesim.cpp"
OUT_H = Path(__file__).resolve().parent


def generate(readfirst: bool) -> str:
    text = SRC.read_text()

    if readfirst:
        old_rw = """    for (auto [mi, ev] : mfire) {
      Macro &m = macros[mi];
      if (ev == 2 && !m.csb0_r) {
        ++m.writes;
        int slice = m.dw / m.nwm;
        for (int i = 0; i < m.dw; ++i) if (m.wmask0_r[i / slice]) m.mem[size_t(m.addr0_r) * m.dw + i] = m.din0_r[i];
      }
    }
    for (auto [mi, ev] : mfire) {
      Macro &m = macros[mi];
      if (ev == 3 && !m.csb1_r) {
        ++m.reads;
        for (int i = 0; i < m.dw; ++i) dout_updates.push_back({m.dout1[i], m.mem[size_t(m.addr1_r) * m.dw + i]});
      }
    }"""
        new_rw = """    // Read-first variant matching RTL OpenRAM behavioral semantics
    for (auto [mi, ev] : mfire) {
      Macro &m = macros[mi];
      if (ev == 3 && !m.csb1_r) {
        ++m.reads;
        for (int i = 0; i < m.dw; ++i) dout_updates.push_back({m.dout1[i], m.mem[size_t(m.addr1_r) * m.dw + i]});
      }
    }
    for (auto [mi, ev] : mfire) {
      Macro &m = macros[mi];
      if (ev == 2 && !m.csb0_r) {
        ++m.writes;
        int slice = m.dw / m.nwm;
        for (int i = 0; i < m.dw; ++i) if (m.wmask0_r[i / slice]) m.mem[size_t(m.addr0_r) * m.dw + i] = m.din0_r[i];
      }
    }"""
        assert text.count(old_rw) == 1
        text = text.replace(old_rw, new_rw, 1)

    # 1. Remove tc/t1/last_t and add scratch vectors + union-find helpers
    old_vecs = "static std::vector<uint64_t> tc, t1, last_t;"
    new_vecs = (
        "static std::vector<std::pair<int, int>> settle_updates, settle_dout_updates;\n"
        "static std::vector<std::pair<int, int>> settle_mfire;\n"
        "static std::vector<int> uf_parent;\n"
        "static inline int uf_find(int x) {\n"
        "  while (uf_parent[x] != x) { uf_parent[x] = uf_parent[uf_parent[x]]; x = uf_parent[x]; }\n"
        "  return x;\n"
        "}"
    )
    assert text.count(old_vecs) == 1
    text = text.replace(old_vecs, new_vecs, 1)

    old_setnet_t = "  if (val[net]) t1[net] += now - last_t[net];\n  last_t[net] = now;\n  ++tc[net];\n"
    assert text.count(old_setnet_t) == 1
    text = text.replace(old_setnet_t, "", 1)

    old_settle_vecs = (
        "    std::vector<std::pair<int, int>> updates, dout_updates;\n"
        "    std::vector<std::pair<int, int>> mfire;  // macro, event (0 pos clk0, 1 pos clk1, 2 neg clk0, 3 neg clk1)"
    )
    new_settle_vecs = (
        "    auto &updates = settle_updates; updates.clear();\n"
        "    auto &dout_updates = settle_dout_updates; dout_updates.clear();\n"
        "    auto &mfire = settle_mfire; mfire.clear();"
    )
    assert text.count(old_settle_vecs) == 1
    text = text.replace(old_settle_vecs, new_settle_vecs, 1)

    old_win = (
        "struct Window {\n"
        "  long index, begin, end = -1, checked = 0, mismatched = 0;\n"
        "  std::vector<uint64_t> base_reads, base_writes, reads, writes;\n"
        "  bool saved = false;\n"
        "  std::vector<uint64_t> base_tc, base_t1;\n"
        "  uint64_t toggles = 0;\n"
        "};\n\n"
        "static inline uint64_t high_time(int n) { return t1[n] + (val[n] ? now - last_t[n] : 0); }"
    )
    new_win = (
        "struct Window {\n"
        "  long index, begin, end = -1, checked = 0, mismatched = 0;\n"
        "  std::vector<uint64_t> base_reads, base_writes, reads, writes;\n"
        "  bool saved = false;\n"
        "  uint64_t toggles = 0;\n"
        "};"
    )
    assert text.count(old_win) == 1
    text = text.replace(old_win, new_win, 1)

    # 2. Parse program without immediately wiring fanout lists; collapse identity buffers via union-find; then wire canonical nets!
    old_load = """  while (std::getline(prog, line)) {
    std::istringstream s(line); s >> tag;
    if (tag == "NETS") {
      s >> nets >> const0 >> const1;
      fan_lists.resize(nets); clk_lists.resize(nets); async_lists.resize(nets); ffan_lists.resize(nets);
    } else if (tag == "PORT") { std::string name; int w; s >> name >> w; ports[name] = read_ints(s, w); }
    else if (tag == "C" || tag == "L") {
      Element e; e.kind = tag == "C" ? 0 : 2; s >> e.out >> e.level;
      if (e.kind == 2) e.en = read_fn(s);
      e.f = read_fn(s);
      int idx = int(elems.size());
      for (int i = 0; i < e.f.n; ++i) fan_lists[e.f.in[i]].push_back(idx);
      if (e.kind == 2) for (int i = 0; i < e.en.n; ++i) fan_lists[e.en.in[i]].push_back(idx);
      elems.push_back(e);
    } else if (tag == "F") {
      Flop f; s >> f.clk >> f.pol >> f.iq; f.ns = read_fn(s); f.clr = read_fn(s); f.pre = read_fn(s);
      int idx = int(flops.size());
      auto key = std::make_pair(f.clk, f.pol);
      auto it = group_of.find(key);
      if (it == group_of.end()) {
        it = group_of.emplace(key, int(groups.size())).first;
        groups.push_back(Group{f.pol, {}});
        clk_lists[f.clk].push_back(it->second);
      }
      f.group = it->second;
      for (int i = 0; i < f.ns.n; ++i) ffan_lists[f.ns.in[i]].push_back(idx);
      for (const Fn *a : {&f.clr, &f.pre}) for (int i = 0; i < a->n; ++i) async_lists[a->in[i]].push_back(idx);
      flops.push_back(f);
    } else if (tag == "M") {
      Macro m; s >> m.dw >> m.aw >> m.nwm >> m.clk0 >> m.csb0 >> m.clk1 >> m.csb1;
      m.addr0 = read_ints(s, m.aw); int wm; s >> wm; m.wmask0 = read_ints(s, wm); m.din0 = read_ints(s, m.dw);
      m.addr1 = read_ints(s, m.aw); m.dout1 = read_ints(s, m.dw);
      m.wmask0_r.assign(m.nwm, 0); m.din0_r.assign(m.dw, 0); m.mem.assign(size_t(m.dw) << m.aw, 0);
      int idx = int(macros.size());
      clk_lists[m.clk0].push_back(-(2 * idx + 0) - 1);
      clk_lists[m.clk1].push_back(-(2 * idx + 1) - 1);
      macros.push_back(std::move(m));
    }
  }
  auto csr = [](std::vector<std::vector<int>> &lists, std::vector<int> &off, std::vector<int> &flat) {
    off.assign(lists.size() + 1, 0);
    for (size_t i = 0; i < lists.size(); ++i) off[i + 1] = off[i] + int(lists[i].size());
    flat.reserve(off.back());
    for (auto &l : lists) { flat.insert(flat.end(), l.begin(), l.end()); std::vector<int>().swap(l); }
  };
  csr(fan_lists, fan_off, fan); csr(clk_lists, clk_off, clk_fan); csr(async_lists, async_off, async_fan); csr(ffan_lists, ffan_off, ffan);
  int max_level = 0;
  for (auto &e : elems) max_level = std::max(max_level, e.level);
  bucket.assign(max_level + 1, {});
  val.assign(nets, 0); tc.assign(nets, 0); t1.assign(nets, 0); last_t.assign(nets, 0); changed_epoch.assign(nets, 0);"""

    new_load = """  while (std::getline(prog, line)) {
    std::istringstream s(line); s >> tag;
    if (tag == "NETS") {
      s >> nets >> const0 >> const1;
      fan_lists.resize(nets); clk_lists.resize(nets); async_lists.resize(nets); ffan_lists.resize(nets);
      uf_parent.resize(nets); for (int i = 0; i < nets; ++i) uf_parent[i] = i;
    } else if (tag == "PORT") { std::string name; int w; s >> name >> w; ports[name] = read_ints(s, w); }
    else if (tag == "C" || tag == "L") {
      Element e; e.kind = tag == "C" ? 0 : 2; s >> e.out >> e.level;
      if (e.kind == 2) e.en = read_fn(s);
      e.f = read_fn(s);
      if (e.kind == 0 && e.f.n == 1 && e.f.tt == 2ULL) {
        int r_in = uf_find(e.f.in[0]), r_out = uf_find(e.out);
        if (r_out != r_in) { uf_parent[r_out] = r_in; continue; }
      }
      elems.push_back(e);
    } else if (tag == "F") {
      Flop f; s >> f.clk >> f.pol >> f.iq; f.ns = read_fn(s); f.clr = read_fn(s); f.pre = read_fn(s);
      flops.push_back(f);
    } else if (tag == "M") {
      Macro m; s >> m.dw >> m.aw >> m.nwm >> m.clk0 >> m.csb0 >> m.clk1 >> m.csb1;
      m.addr0 = read_ints(s, m.aw); int wm; s >> wm; m.wmask0 = read_ints(s, wm); m.din0 = read_ints(s, m.dw);
      m.addr1 = read_ints(s, m.aw); m.dout1 = read_ints(s, m.dw);
      m.wmask0_r.assign(m.nwm, 0); m.din0_r.assign(m.dw, 0); m.mem.assign(size_t(m.dw) << m.aw, 0);
      macros.push_back(std::move(m));
    }
  }
  auto remap_fn = [&](Fn &fn) { for (int i = 0; i < fn.n; ++i) fn.in[i] = uf_find(fn.in[i]); };
  if (const0 >= 0) const0 = uf_find(const0);
  if (const1 >= 0) const1 = uf_find(const1);
  for (auto &[pname, pvec] : ports) for (int &n : pvec) n = uf_find(n);
  for (size_t idx = 0; idx < elems.size(); ++idx) {
    Element &e = elems[idx];
    e.out = uf_find(e.out);
    remap_fn(e.f);
    if (e.kind == 2) remap_fn(e.en);
    for (int i = 0; i < e.f.n; ++i) fan_lists[e.f.in[i]].push_back(int(idx));
    if (e.kind == 2) for (int i = 0; i < e.en.n; ++i) fan_lists[e.en.in[i]].push_back(int(idx));
  }
  for (size_t idx = 0; idx < flops.size(); ++idx) {
    Flop &f = flops[idx];
    f.clk = uf_find(f.clk); f.iq = uf_find(f.iq);
    remap_fn(f.ns); remap_fn(f.clr); remap_fn(f.pre);
    auto key = std::make_pair(f.clk, f.pol);
    auto it = group_of.find(key);
    if (it == group_of.end()) {
      it = group_of.emplace(key, int(groups.size())).first;
      groups.push_back(Group{f.pol, {}});
      clk_lists[f.clk].push_back(it->second);
    }
    f.group = it->second;
    for (int i = 0; i < f.ns.n; ++i) ffan_lists[f.ns.in[i]].push_back(int(idx));
    for (const Fn *a : {&f.clr, &f.pre}) for (int i = 0; i < a->n; ++i) async_lists[a->in[i]].push_back(int(idx));
  }
  for (size_t idx = 0; idx < macros.size(); ++idx) {
    Macro &m = macros[idx];
    m.clk0 = uf_find(m.clk0); m.csb0 = uf_find(m.csb0); m.clk1 = uf_find(m.clk1); m.csb1 = uf_find(m.csb1);
    for (int &n : m.addr0) n = uf_find(n);
    for (int &n : m.wmask0) n = uf_find(n);
    for (int &n : m.din0) n = uf_find(n);
    for (int &n : m.addr1) n = uf_find(n);
    for (int &n : m.dout1) n = uf_find(n);
    clk_lists[m.clk0].push_back(-(2 * int(idx) + 0) - 1);
    clk_lists[m.clk1].push_back(-(2 * int(idx) + 1) - 1);
  }
  auto csr = [](std::vector<std::vector<int>> &lists, std::vector<int> &off, std::vector<int> &flat) {
    off.assign(lists.size() + 1, 0);
    for (size_t i = 0; i < lists.size(); ++i) off[i + 1] = off[i] + int(lists[i].size());
    flat.reserve(off.back());
    for (auto &l : lists) { flat.insert(flat.end(), l.begin(), l.end()); std::vector<int>().swap(l); }
  };
  csr(fan_lists, fan_off, fan); csr(clk_lists, clk_off, clk_fan); csr(async_lists, async_off, async_fan); csr(ffan_lists, ffan_off, ffan);
  int max_level = 0;
  for (auto &e : elems) max_level = std::max(max_level, e.level);
  bucket.assign(max_level + 1, {});
  val.assign(nets, 0); changed_epoch.assign(nets, 0);"""
    assert text.count(old_load) == 1
    text = text.replace(old_load, new_load, 1)

    # 3. Skip reading saifmap.txt and writing SAIF file (keep macro reads/writes!)
    old_saif = """  // SAIF instance map (kept in memory: name lines and pin -> net)
  std::vector<std::string> map_lines;
  {
    std::ifstream map(argv[2]);
    while (std::getline(map, line)) map_lines.push_back(line);
  }
  long saif_instances = 0, saif_pins = 0;
  auto write_saif = [&](const std::string &path, Window &w) {
    uint64_t duration = uint64_t(w.end - w.begin) * 10000;
    FILE *out = std::fopen(path.c_str(), "w");
    std::fprintf(out, "(SAIFILE\\n(SAIFVERSION \\"2.0\\")\\n(DIRECTION \\"backward\\")\\n(PROGRAM_NAME \\"student-mini-gatesim\\")\\n"
                 "(DIVIDER / )\\n(TIMESCALE 1ps)\\n(DURATION %llu)\\n (INSTANCE TOP\\n  (INSTANCE %s\\n",
                 (unsigned long long)duration, map_lines[0].c_str());
    auto net_line = [&](const char *name, size_t len, int n) {
      uint64_t hi = high_time(n) - w.base_t1[n];
      if (hi > duration) hi = duration;
      std::fprintf(out, "     (%.*s (T0 %llu) (T1 %llu) (TZ 0) (TX 0) (TB 0) (TC %llu))\\n", int(len), name,
                   (unsigned long long)(duration - hi), (unsigned long long)hi, (unsigned long long)(tc[n] - w.base_tc[n]));
    };
    bool open_inst = false, open_ports = false;
    saif_instances = saif_pins = 0;
    for (size_t i = 1; i < map_lines.size(); ++i) {
      const std::string &l = map_lines[i];
      if (l.empty()) continue;
      if (l[0] == 'I' || l[0] == 'D' || l[0] == 'X') {
        if (open_ports) { std::fprintf(out, "   )\\n"); open_ports = false; }
        if (open_inst) { std::fprintf(out, "    )\\n   )\\n"); open_inst = false; }
        if (l[0] == 'I') { std::fprintf(out, "   (INSTANCE %s\\n    (NET\\n", l.c_str() + 2); open_inst = true; ++saif_instances; }
        else if (l[0] == 'D') std::fprintf(out, "  (INSTANCE %s\\n", l.c_str() + 2);   // hard-block scope
        else std::fprintf(out, "  )\\n");
      } else if (l[0] == 'P' || l[0] == 'T') {
        if (l[0] == 'T' && !open_ports) { std::fprintf(out, "   (NET\\n"); open_ports = true; }
        size_t sp = l.rfind(' ');
        net_line(l.c_str() + 2, sp - 2, std::atoi(l.c_str() + sp + 1));
        if (l[0] == 'P') ++saif_pins;
      }
    }
    if (open_ports) std::fprintf(out, "   )\\n");
    if (open_inst) std::fprintf(out, "    )\\n   )\\n");
    std::fprintf(out, "  )\\n )\\n)\\n");
    std::fclose(out);
    uint64_t toggles = 0;
    for (int n = 0; n < nets; ++n) toggles += tc[n] - w.base_tc[n];
    w.toggles = toggles;
    w.saved = true;
    for (size_t i = 0; i < macros.size(); ++i) { w.reads.push_back(macros[i].reads - w.base_reads[i]); w.writes.push_back(macros[i].writes - w.base_writes[i]); }
  };
  auto open_window = [&](long index, long cycle) {
    Window w; w.index = index; w.begin = cycle;
    for (auto &m : macros) { w.base_reads.push_back(m.reads); w.base_writes.push_back(m.writes); }
    w.base_tc = tc; w.base_t1.resize(nets);
    for (int n = 0; n < nets; ++n) w.base_t1[n] = high_time(n);
    return w;
  };"""

    new_saif = """  long saif_instances = 0, saif_pins = 0;
  auto write_saif = [&](const std::string &, Window &w) {
    w.toggles = 0;
    w.saved = false;
    for (size_t i = 0; i < macros.size(); ++i) { w.reads.push_back(macros[i].reads - w.base_reads[i]); w.writes.push_back(macros[i].writes - w.base_writes[i]); }
  };
  auto open_window = [&](long index, long cycle) {
    Window w; w.index = index; w.begin = cycle;
    for (auto &m : macros) { w.base_reads.push_back(m.reads); w.base_writes.push_back(m.writes); }
    return w;
  };"""
    assert text.count(old_saif) == 1
    text = text.replace(old_saif, new_saif, 1)

    text = text.replace(
        "Window keep = *active; keep.base_tc.clear(); keep.base_t1.clear(); keep.base_tc.shrink_to_fit(); keep.base_t1.shrink_to_fit();",
        "Window keep = *active;",
    )
    return text


for name, rf in [("gatesim_nosaif", False), ("gatesim_nosaif_readfirst", True)]:
    cpp = OUT_H / f"{name}.cpp"
    cpp.write_text(generate(rf))
    exe = OUT_H / name
    subprocess.run(["g++", "-O3", "-march=native", "-flto", "-std=c++17", "-o", str(exe), str(cpp)], check=True)
    print(f"Built {exe}")