#include "interval_wire.hpp"

#include <algorithm>
#include <charconv>
#include <map>
#include <numeric>
#include <sstream>
#include <utility>
#include <vector>

namespace wire {
namespace {
using Check = std::function<bool()>;
constexpr int max_vertices = 100000, max_events = 100000;
constexpr int witness_budget = 2000000;

void poll(const Check& cancelled) {
    if (cancelled && cancelled()) throw Cancelled();
}

[[noreturn]] void invalid(int line, const std::string& why) {
    throw Invalid("line " + std::to_string(line) + ": " + why);
}

int number(const std::string& token, int maximum, int line) {
    int value = 0;
    if (token.empty() || token.front() < '0' || token.front() > '9')
        invalid(line, "expected unsigned decimal integer");
    auto result = std::from_chars(token.data(), token.data() + token.size(), value);
    if (result.ec != std::errc{} || result.ptr != token.data() + token.size() || value > maximum)
        invalid(line, "integer out of range or malformed");
    return value;
}

bool legal_id(const std::string& id) {
    return !id.empty() && id.size() <= 32 && std::all_of(id.begin(), id.end(), [](char c) {
        return (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') ||
               (c >= '0' && c <= '9') || c == '_' || c == '-';
    });
}

struct Edge { std::string id; int u, v, start, end; };
enum class Op { update, ask, path };
struct Event { Op op = Op::update; int u = 0, v = 0, line = 0; };
struct History { int vertices = -1; std::vector<Edge> edges; std::vector<Event> events; };

History parse(const std::string& source, const Check& cancelled) {
    if (source.size() > max_bytes) throw Invalid("input exceeds 4 MiB");
    History h;
    std::map<std::string, int> live;
    std::istringstream input(source);
    std::string raw;
    int line = 0;
    while (std::getline(input, raw)) {
        poll(cancelled);
        ++line;
        if (raw.size() > 4096) invalid(line, "line exceeds 4096 bytes");
        const auto comment = raw.find('#');
        if (comment != std::string::npos) raw.resize(comment);
        std::istringstream tokens(raw);
        std::vector<std::string> p;
        for (std::string token; tokens >> token;) p.push_back(token);
        if (p.empty()) continue;
        if (h.vertices < 0) {
            if (p.size() != 2 || p[0] != "vertices") invalid(line, "expected vertices N");
            h.vertices = number(p[1], max_vertices, line);
            continue;
        }
        const int tick = static_cast<int>(h.events.size());
        if (tick == max_events) invalid(line, "more than 100000 events");
        Event e;
        if (p[0] == "add" && p.size() == 4) {
            if (!legal_id(p[1])) invalid(line, "invalid edge ID");
            if (live.count(p[1])) invalid(line, "edge ID already active");
            int u = number(p[2], h.vertices - 1, line), v = number(p[3], h.vertices - 1, line);
            live.emplace(p[1], static_cast<int>(h.edges.size()));
            h.edges.push_back({p[1], u, v, tick, -1});
        } else if (p[0] == "del" && p.size() == 2) {
            auto it = live.find(p[1]);
            if (it == live.end()) invalid(line, "edge ID is not active");
            h.edges[it->second].end = tick;
            live.erase(it);
        } else if ((p[0] == "ask" || p[0] == "path") && p.size() == 3) {
            e = {p[0] == "ask" ? Op::ask : Op::path, number(p[1], h.vertices - 1, line),
                 number(p[2], h.vertices - 1, line), line};
        } else {
            invalid(line, "unknown command or incorrect argument count");
        }
        h.events.push_back(e);
    }
    if (h.vertices < 0) throw Invalid("missing vertices N header");
    for (auto& edge : h.edges)
        if (edge.end < 0) edge.end = static_cast<int>(h.events.size());
    return h;
}

struct Change { int child, parent, edge; };

class Forest {
public:
    explicit Forest(int n) : components(n), parent(n), size(n, 1), adjacent(n) {
        std::iota(parent.begin(), parent.end(), 0);
    }

    int root(int u) const {
        while (u != parent[u]) u = parent[u];
        return u;
    }

    void join(int edge_id, const Edge& e) {
        int a = root(e.u), b = root(e.v);
        if (a == b) return;
        if (size[a] < size[b]) std::swap(a, b);
        parent[b] = a;
        size[a] += size[b];
        adjacent[e.u].push_back({e.v, edge_id});
        adjacent[e.v].push_back({e.u, edge_id});
        log.push_back({b, a, edge_id});
        --components;
        ++merges;
    }

    void rollback(std::size_t mark, const std::vector<Edge>& edges) {
        while (log.size() > mark) {
            auto [child, winner, id] = log.back();
            log.pop_back();
            parent[child] = child;
            size[winner] -= size[child];
            const Edge& e = edges[id];
            adjacent[e.u].pop_back();
            adjacent[e.v].pop_back();
            ++components;
            ++rollbacks;
        }
    }

    int components, merges = 0, rollbacks = 0;
    std::vector<int> parent, size;
    // Contains original edges that caused successful unions, indexed by vertex.
    // Rollback removes adjacency entries in the same LIFO order as successful joins.
    std::vector<std::vector<std::pair<int,int>>> adjacent;
    std::vector<Change> log;
};

class Evaluation {
    const History& h;
    const Check& cancelled;
    Forest forest;
    int base = 1, placements = 0, queries = 0, witness_work = 0;
    std::vector<std::vector<int>> bucket;
    std::vector<int> seen, previous, via;
    std::ostringstream out;

    void charge(int line) {
        if (++witness_work > witness_budget) invalid(line, "witness work exceeds 2000000; use ask or split the history");
        if (witness_work % 256 == 0) poll(cancelled);
    }

    void witness(int tick, const Event& e, bool connected) {
        std::vector<int> queue{e.u};
        seen[e.u] = tick;
        charge(e.line);
        for (std::size_t head = 0; head < queue.size() && seen[e.v] != tick; ++head) {
            int u = queue[head];
            for (auto [v, id] : forest.adjacent[u]) {
                charge(e.line);
                if (seen[v] == tick) continue;
                charge(e.line);
                seen[v] = tick;
                previous[v] = u;
                via[v] = id;
                queue.push_back(v);
                if (v == e.v) break;
            }
        }
        if (connected) {
            std::vector<int> path;
            for (int v = e.v; v != e.u; v = previous[v]) path.push_back(via[v]);
            out << ",\"path\":[";
            bool first = true;
            for (auto it = path.rbegin(); it != path.rend(); ++it) {
                if (!first) out << ',';
                first = false;
                const auto& edge = h.edges[*it];
                out << "{\"id\":\"" << edge.id << "\",\"add\":" << edge.start << '}';
            }
        } else {
            std::sort(queue.begin(), queue.end());
            out << ",\"cut\":[";
            for (std::size_t i = 0; i < queue.size(); ++i) {
                if (i) out << ',';
                out << queue[i];
            }
        }
        out << ']';
    }

    void answer(int tick, int active) {
        const auto& e = h.events[tick];
        if (e.op == Op::update) return;
        ++queries;
        int root = forest.root(e.u);
        bool connected = root == forest.root(e.v);
        out << "{\"t\":" << tick << ",\"query\":\"" << (e.op == Op::path ? "path" : "ask")
            << "\",\"u\":" << e.u << ",\"v\":" << e.v << ",\"connected\":" << (connected ? "true" : "false")
            << ",\"size_u\":" << forest.size[root] << ",\"components\":" << forest.components
            << ",\"active\":" << active;
        if (e.op == Op::path) witness(tick, e, connected);
        out << "}\n";
    }

    void visit(int node, int left, int width, int active) {
        if (left >= static_cast<int>(h.events.size())) return;
        poll(cancelled);
        const auto mark = forest.log.size();
        for (std::size_t i = 0; i < bucket[node].size(); ++i) {
            if (i % 256 == 0) poll(cancelled);
            int id = bucket[node][i];
            forest.join(id, h.edges[id]);
        }
        active += static_cast<int>(bucket[node].size());
        if (width == 1) answer(left, active);
        else {
            visit(node * 2, left, width / 2, active);
            visit(node * 2 + 1, left + width / 2, width / 2, active);
        }
        forest.rollback(mark, h.edges);
    }

public:
    Evaluation(const History& history, const Check& check)
        : h(history), cancelled(check), forest(h.vertices), seen(h.vertices, -1),
          previous(h.vertices), via(h.vertices) {}

    std::string evaluate() {
        while (base < static_cast<int>(h.events.size())) base *= 2;
        bucket.resize(2 * base);
        for (int id = 0; id < static_cast<int>(h.edges.size()); ++id) {
            poll(cancelled);
            const auto& e = h.edges[id];
            int l = base + e.start, r = base + e.end;
            while (l < r) {
                if (l % 2) { bucket[l++].push_back(id); ++placements; }
                if (r % 2) { bucket[--r].push_back(id); ++placements; }
                l /= 2;
                r /= 2;
            }
        }
        visit(1, 0, base, 0);
        out << "{\"summary\":{\"vertices\":" << h.vertices << ",\"events\":" << h.events.size()
            << ",\"queries\":" << queries << ",\"lifetimes\":" << h.edges.size()
            << ",\"placements\":" << placements << ",\"merges\":" << forest.merges
            << ",\"rollbacks\":" << forest.rollbacks << ",\"witness_work\":" << witness_work << "}}\n";
        return out.str();
    }
};
} // namespace

std::string run(const std::string& source, const std::function<bool()>& cancelled) {
    poll(cancelled);
    History history = parse(source, cancelled);
    return Evaluation(history, cancelled).evaluate();
}
} // namespace wire
