def test_package_imports() -> None:
    import slack_service
    import slack_service.service
    import slack_service.utils

    assert slack_service.__doc__
