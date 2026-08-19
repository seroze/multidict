//! Rust storage backend for the `multidict` package.
//!
//! Mirrors the interface of `ListStorage` in `storage.py`.  The interface is
//! coarse on purpose: `find` returns every matching index in one call, and
//! case folding happens here rather than through a Python callback, so a
//! lookup never crosses the language boundary more than once.

use pyo3::exceptions::{PyIndexError, PyKeyError};
use pyo3::prelude::*;

/// A flat list of `(key, value)` pairs, with the normalized form of each key
/// cached alongside it so a scan never re-folds a key it has already seen.
#[pyclass(module = "multidict._multidict_rs")]
struct RustStorage {
    case_insensitive: bool,
    keys: Vec<String>,
    normed: Vec<String>,
    values: Vec<PyObject>,
}

impl RustStorage {
    fn fold(&self, key: &str) -> String {
        if self.case_insensitive {
            key.to_lowercase()
        } else {
            key.to_string()
        }
    }

    fn push(&mut self, key: String, value: PyObject) {
        self.normed.push(self.fold(&key));
        self.keys.push(key);
        self.values.push(value);
    }

    fn check(&self, index: usize) -> PyResult<()> {
        if index >= self.keys.len() {
            return Err(PyIndexError::new_err("storage index out of range"));
        }
        Ok(())
    }
}

#[pymethods]
impl RustStorage {
    #[new]
    #[pyo3(signature = (case_insensitive = false))]
    fn new(case_insensitive: bool) -> Self {
        RustStorage {
            case_insensitive,
            keys: Vec::new(),
            normed: Vec::new(),
            values: Vec::new(),
        }
    }

    #[getter]
    fn case_insensitive(&self) -> bool {
        self.case_insensitive
    }

    fn norm(&self, key: &str) -> String {
        self.fold(key)
    }

    fn __len__(&self) -> usize {
        self.keys.len()
    }

    // -- lookup ----------------------------------------------------------

    /// Every index whose key matches, in ascending order.
    fn find(&self, key: &str) -> Vec<usize> {
        let key = self.fold(key);
        self.normed
            .iter()
            .enumerate()
            .filter(|(_, k)| *k == &key)
            .map(|(i, _)| i)
            .collect()
    }

    /// The first matching index, or -1.
    fn find_first(&self, key: &str) -> isize {
        let key = self.fold(key);
        match self.normed.iter().position(|k| k == &key) {
            Some(index) => index as isize,
            None => -1,
        }
    }

    fn value_at(&self, py: Python<'_>, index: usize) -> PyResult<PyObject> {
        self.check(index)?;
        Ok(self.values[index].clone_ref(py))
    }

    fn items(&self, py: Python<'_>) -> Vec<(String, PyObject)> {
        self.keys
            .iter()
            .cloned()
            .zip(self.values.iter().map(|v| v.clone_ref(py)))
            .collect()
    }

    fn keys(&self) -> Vec<String> {
        self.keys.clone()
    }

    fn values(&self, py: Python<'_>) -> Vec<PyObject> {
        self.values.iter().map(|v| v.clone_ref(py)).collect()
    }

    fn normed_items(&self, py: Python<'_>) -> Vec<(String, PyObject)> {
        self.normed
            .iter()
            .cloned()
            .zip(self.values.iter().map(|v| v.clone_ref(py)))
            .collect()
    }

    // -- mutation --------------------------------------------------------

    fn append(&mut self, key: String, value: PyObject) {
        self.push(key, value);
    }

    fn extend(&mut self, pairs: Vec<(String, PyObject)>) {
        self.keys.reserve(pairs.len());
        for (key, value) in pairs {
            self.push(key, value);
        }
    }

    /// Discard everything and store `pairs` instead.
    fn replace(&mut self, pairs: Vec<(String, PyObject)>) {
        self.keys.clear();
        self.normed.clear();
        self.values.clear();
        self.extend(pairs);
    }

    fn pop_at(&mut self, index: usize) -> PyResult<PyObject> {
        self.check(index)?;
        self.keys.remove(index);
        self.normed.remove(index);
        Ok(self.values.remove(index))
    }

    fn pop_last(&mut self) -> PyResult<(String, PyObject)> {
        self.normed.pop();
        match (self.keys.pop(), self.values.pop()) {
            (Some(key), Some(value)) => Ok((key, value)),
            _ => Err(PyKeyError::new_err("empty multidict")),
        }
    }

    /// Remove every listed index.  `indices` must be ascending.
    fn remove_at(&mut self, indices: Vec<usize>) {
        // back-to-front, so earlier removals do not shift later indices
        for &index in indices.iter().rev() {
            if index < self.keys.len() {
                self.keys.remove(index);
                self.normed.remove(index);
                self.values.remove(index);
            }
        }
    }

    fn clear(&mut self) {
        self.keys.clear();
        self.normed.clear();
        self.values.clear();
    }
}

#[pymodule]
fn _multidict_rs(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_class::<RustStorage>()?;
    Ok(())
}
