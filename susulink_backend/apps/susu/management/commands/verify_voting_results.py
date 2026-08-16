import logging

from django.core.management.base import BaseCommand
from django.db.models import Count

from apps.susu.models.voting import Vote, VotingCandidateResult, VotingResult, VotingSession

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Verify finalized voting session results for integrity."

    def add_arguments(self, parser):
        parser.add_argument("--cycle", type=str, help="Cycle UUID to verify")
        parser.add_argument("--session", type=str, help="Voting session UUID to verify")

    def handle(self, *args, **options):
        sessions = VotingSession.objects.filter(status=VotingSession.Status.FINALIZED)
        if options["session"]:
            sessions = sessions.filter(id=options["session"])
        elif options["cycle"]:
            sessions = sessions.filter(round__cycle_id=options["cycle"])

        checked = 0
        mismatches = 0
        for session in sessions:
            checked += 1
            try:
                result = VotingResult.objects.get(session=session)
            except VotingResult.DoesNotExist:
                self.stderr.write(f"Session {session.id} finalized but has no VotingResult.")
                mismatches += 1
                continue

            vote_counts = Vote.objects.filter(session=session).values("candidate").annotate(total=Count("id"))
            counts = {vc["candidate"]: vc["total"] for vc in vote_counts}

            db_results = VotingCandidateResult.objects.filter(result=result).select_related("candidate")
            for cr in db_results:
                expected = counts.get(cr.candidate_id, 0)
                if cr.vote_count != expected:
                    self.stderr.write(
                        f"Session {session.id}: candidate {cr.candidate_id} has {cr.vote_count} in result but {expected} ballots."
                    )
                    mismatches += 1

        self.stdout.write(f"Sessions checked: {checked}")
        self.stdout.write(f"Mismatches: {mismatches}")
        if mismatches:
            raise SystemExit(1)
        self.stdout.write("All finalized voting sessions verified.")
