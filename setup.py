"""
Setup configuration for the SLA Agent package.
"""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

with open("requirements.txt", "r", encoding="utf-8") as fh:
    requirements = [line.strip() for line in fh if line.strip() and not line.startswith("#")]

setup(
    name="sla-agent",
    version="1.0.0",
    author="SLA Agent Team",
    author_email="sla-agent@company.com",
    description="An autonomous Python agent for Azure SDK SLA reporting and monitoring",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/your-org/sla-agent",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Topic :: Software Development :: Quality Assurance",
        "Topic :: System :: Monitoring",
    ],
    python_requires=">=3.8",
    install_requires=requirements,
    extras_require={
        "dev": [
            "pytest>=7.4.0",
            "pytest-cov>=4.1.0",
            "pytest-asyncio>=0.21.0",
            "black>=23.11.0",
            "isort>=5.12.0",
            "flake8>=6.1.0",
            "mypy>=1.7.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "sla-agent=sla_agent.__main__:main",
        ],
    },
    include_package_data=True,
    package_data={
        "sla_agent": [
            "reporting/templates/*.html",
            "dashboard/templates/*.html",
            "dashboard/static/*",
        ],
    },
)