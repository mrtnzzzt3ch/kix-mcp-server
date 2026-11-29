"""Redacted argument errors shared by local operator commands."""

import argparse


class SafeParser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        self.print_usage()
        self.exit(2, "Invalid seed arguments. Never pass credentials on the command line.\n")
