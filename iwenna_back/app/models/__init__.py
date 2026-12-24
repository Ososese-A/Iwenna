"""One small module per MongoDB collection."""


def create_indexes(app):
    from pymongo.errors import PyMongoError

    from app.models import lead, run, user

    try:
        for model in (user, lead, run):
            model.create_indexes()
    except PyMongoError:
        app.logger.warning("MongoDB is not answering, so indexes were not created yet.")
