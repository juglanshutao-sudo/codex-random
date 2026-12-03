"""Local browser and CLI for correlated attendance."""
import argparse
import csv
import json
import sys
from dataclasses import asdict
from decimal import Decimal
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from model import Scenario, cross_scores, solve

COLUMNS = ("bookings","sizes","prob_empty","prob_exact","prob_over","expected_empty","expected_over","loss","independent_loss")


def write_rows(stream, rows):
    out = csv.DictWriter(stream,fieldnames=COLUMNS,extrasaction="ignore",lineterminator="\n")
    out.writeheader()
    for r in rows:
        out.writerow({**r,"sizes":"|".join(map(str,r["sizes"]))})


def write_pmfs(stream, rows):
    out = csv.writer(stream,lineterminator="\n")
    out.writerow(["bookings","arrivals","probability"])
    for r in rows:
        out.writerows((r["bookings"],k,m) for k,m in enumerate(r["pmf"]))


def groups_arg(value):
    if not value:
        return ()
    try:
        return tuple(int(s.strip()) for s in value.split(","))
    except ValueError:
        raise argparse.ArgumentTypeError("组序列请输入用半角逗号分隔的正整数")


def serve(port):
    page = Path(__file__).with_name("web").joinpath("index.html").read_bytes()

    class Handler(BaseHTTPRequestHandler):
        def reply(self,status,body,mime):
            self.send_response(status)
            self.send_header("Content-Type",mime)
            self.send_header("Content-Length",str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path == "/":
                self.reply(200,page,"text/html; charset=utf-8")
            else:
                self.send_error(404)

        def do_POST(self):
            if self.path != "/model":
                return self.send_error(404)
            try:
                length = int(self.headers.get("Content-Length",-1))
                if not 2 <= length <= 12000:
                    raise ValueError("参数长度超出范围")
                scenario = Scenario(**json.loads(self.rfile.read(length)))
                result = solve(scenario)
                result["cross"] = cross_scores(scenario,result)
                self.reply(200,json.dumps(result,allow_nan=False,default=str).encode(),"application/json")
            except (ValueError,TypeError) as err:
                self.reply(400,json.dumps({"error":str(err)}).encode(),"application/json")

    with ThreadingHTTPServer(("127.0.0.1",port),Handler) as server:
        print(f"http://127.0.0.1:{server.server_port}/",flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


def main():
    parser = argparse.ArgumentParser(description="同团到场与订位上限")
    sub = parser.add_subparsers(dest="command",required=True)
    web = sub.add_parser("serve",help="本地交互工作表")
    web.add_argument("--port",type=int,default=8765)
    run = sub.add_parser("scan",help="扫描订位数并导出 CSV")
    defaults = asdict(Scenario())
    for key in ("capacity","low","high","group"):
        run.add_argument("--"+key,type=int,default=defaults[key])
    for key in ("p","rho","empty","excess"):
        run.add_argument("--"+key,type=float,default=defaults[key])
    run.add_argument("--family",choices=("beta","shared"),default="beta",help="团内倾向：Beta 混合，或共同/独立伯努利混合")
    run.add_argument("--compare",action="store_true",help="显示两种团体机制交叉执行的四项损失和后悔")
    run.add_argument("--groups",type=groups_arg,default=(),help="有序组大小，覆盖上限和容量")
    run.add_argument("--inspect",type=int,metavar="N",help="打印该行的分布和逐项加权损失")
    run.add_argument("--csv",type=Path,help="全部候选指标 CSV")
    run.add_argument("--pmf-csv",type=Path,help="全部候选到场分布 CSV")
    args = parser.parse_args()
    try:
        if args.command == "serve":
            if not 0 <= args.port <= 65535:
                raise ValueError("端口须在 0 至 65535 之间")
            return serve(args.port)
        s = Scenario(**{k:getattr(args,k) for k in defaults})
        if args.inspect is not None and not s.low <= args.inspect <= s.high:
            raise ValueError("--inspect 须在候选区间内")
        if args.csv and args.pmf_csv and args.csv.resolve() == args.pmf_csv.resolve():
            raise ValueError("两份 CSV 需要不同输出路径")
        result = solve(s)
        print("团体最优上限",*result["best"]," 最低期望损失",format(result["best_loss"],".9g"))
        print("个人独立最优上限",*result["independent_best"]," 按团体分布计分",format(result["independent_true_loss"],".9g"))
        print("错设独立的额外成本",format(result["regret"],".9g")," 恰好订满损失",format(result["full"]["loss"],".9g"))
        if args.compare:
            print("true_family,chosen_family,chosen_bookings,true_best_bookings,executed_loss,true_minimum,regret")
            for item in cross_scores(s,result):
                print(",".join(map(str,item.values())))
        for path,writer in ((args.csv,write_rows),(args.pmf_csv,write_pmfs)):
            if path:
                with path.open("w",encoding="utf-8",newline="") as stream:
                    writer(stream,result["rows"])
        if args.inspect is not None:
            row = result["rows"][args.inspect-s.low]
            print("该订位相对最低损失的后悔",format(row["policy_regret"],".9g"))
            write_rows(sys.stdout,[row])
            print("arrivals,probability,weighted_loss")
            for k,m in enumerate(row["pmf"]):
                cost = max(s.capacity-k,0)*s.empty+max(k-s.capacity,0)*s.excess
                weighted_loss = Decimal(str(cost))*Decimal(str(m))
                print(f"{k},{m:.12g},{weighted_loss:.12g}")
    except (OSError,ValueError) as err:
        parser.exit(2,f"输入或输出错误 · {err}\n")


if __name__ == "__main__":
    main()
