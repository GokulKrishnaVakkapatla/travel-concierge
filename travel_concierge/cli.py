import argparse
import json
from .intent import validated_intent
from .workflow import Planner

def main():
    parser=argparse.ArgumentParser(description="Offline travel planning with durable review")
    parser.add_argument("--db",default="travel.sqlite")
    sub=parser.add_subparsers(dest="command",required=True)
    start=sub.add_parser("plan"); start.add_argument("intent")
    resume=sub.add_parser("resume"); resume.add_argument("id"); resume.add_argument("decision",choices=["approve","research","reject"])
    show=sub.add_parser("show"); show.add_argument("id")
    args=parser.parse_args(); planner=Planner(args.db)
    try:
        if args.command=="plan": result=planner.start(validated_intent(args.intent))
        elif args.command=="resume": result=planner.resume(args.id,args.decision)
        else: result=planner.get(args.id)
    except (ValueError,KeyError,TypeError) as error:
        parser.error(str(error))
    print(json.dumps(result,indent=2))

if __name__=="__main__": main()
