"""Commands for the terminal. Run them from iwenna_back, for example `flask --app main backup`."""

import click

from app.models import user
from app.services import ai, backup, digest, jobs


def register_commands(app):
    @app.cli.command("daily-run")
    @click.option("--trigger", type=click.Choice(["schedule", "manual"]), default="schedule")
    def daily_run(trigger):
        """Collect, read, score, back up and send the email."""
        run = jobs.daily_run(trigger)
        if run is None:
            click.echo("Another run is already going.")
            return
        click.echo(f"Run {run['status'].replace('_', ' ')}.")
        for source in run["sources"]:
            click.echo(f"{source['label']}: {source['new']} new of {source['found']}")
        for problem in [*digest.problems(run), run.get("error")]:
            if problem:
                click.echo(f"Problem: {problem}")
        if run["status"] == "failed":
            raise SystemExit(1)

    @app.cli.command("backup")
    def make_backup():
        """Save everything to one file."""
        click.echo(f"Saved {backup.create()}")

    @app.cli.command("restore")
    @click.argument("path", type=click.Path(exists=True, dir_okay=False))
    @click.confirmation_option(prompt="This replaces everything in Iwenna now. Carry on?")
    def restore(path):
        """Replace the database with a backup file."""
        try:
            counts = backup.restore(path)
        except (ValueError, OSError) as error:
            raise click.ClickException(f"The backup was not restored: {error}") from error
        click.echo(", ".join(f"{count} {name}" for name, count in counts.items()))

    @app.cli.command("reset-password")
    @click.password_option()
    def reset_password(password):
        """Choose a new password if you forget yours."""
        if len(password) < 10:
            raise click.ClickException("Use at least 10 characters.")
        if not user.set_password(password):
            raise click.ClickException("There is no account yet. Open the website to make one.")
        click.echo("The password is changed.")

    @app.cli.command("check-ai")
    def check_ai():
        """Say where the AI engine is, or fail when it is not installed."""
        path = ai.find_server()
        if not path:
            raise click.ClickException("The AI engine is not installed.")
        click.echo(f"AI engine: {path}")
