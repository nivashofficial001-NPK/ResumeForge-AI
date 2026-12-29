"""Database relationship and cascade delete tests."""

from app.db.models import Certification, Education, Experience, Job, Language, Project, Resume, Skill


def test_resume_relationships_and_cascade_delete(test_session):
    resume = Resume(title="Cascade Test", full_name="Test User", email="test@example.com")
    resume.education.append(Education(institution="Test Uni", degree="B.Sc"))
    resume.experience.append(Experience(company="Test Co", role="Engineer"))
    resume.skills.append(Skill(skill_name="Python", category="Languages"))
    resume.projects.append(Project(project_name="Demo App"))
    resume.certifications.append(Certification(name="Cert 1"))
    resume.languages.append(Language(language_name="English", proficiency="Native"))
    resume.jobs.append(Job(job_title="Dev", company="Acme", job_description="Python SQL"))

    test_session.add(resume)
    test_session.commit()

    resume_id = resume.id
    assert len(resume_id) == 36
    assert test_session.query(Education).filter_by(resume_id=resume_id).count() == 1
    assert test_session.query(Job).filter_by(resume_id=resume_id).count() == 1

    test_session.delete(resume)
    test_session.commit()

    for model in (Education, Experience, Skill, Project, Certification, Language, Job):
        assert test_session.query(model).filter_by(resume_id=resume_id).count() == 0
